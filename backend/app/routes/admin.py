from fastapi import APIRouter, Depends, HTTPException, Request, Response, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from datetime import datetime, timezone, timedelta
from slugify import slugify
from urllib.parse import urlparse
import secrets, csv, io
from fastapi.responses import StreamingResponse
from app.core.database import get_db
from app.core.security import *
from app.models.entities import *
from app.schemas import *
from app.deps import get_current_admin
from app.services.audit import audit

router = APIRouter(prefix="/api/admin", tags=["admin"])

def valid_url(value):
    p = urlparse(value)
    if p.scheme not in ("http", "https") or not p.netloc or p.username or p.password:
        raise HTTPException(422, "Only valid HTTP/HTTPS URLs are allowed")
    return value

@router.post("/login")
def login(data: AdminLogin, db: Session = Depends(get_db)):
    admin = db.query(Admin).filter(func.lower(Admin.email) == data.email.lower()).first()
    if not admin or not admin.is_active or not verify_password(data.password, admin.password_hash):
        raise HTTPException(401, "Invalid email or password")
    return {"access_token": create_token(str(admin.id), "admin", settings.access_token_minutes),
            "token_type": "bearer", "name": admin.name}

@router.get("/me")
def me(admin: Admin = Depends(get_current_admin)):
    return {"id": admin.id, "name": admin.name, "email": admin.email}

@router.post("/change-password")
def change_password(data: AdminPasswordChange, db: Session = Depends(get_db),
                    admin: Admin = Depends(get_current_admin)):
    if not verify_password(data.current_password, admin.password_hash):
        raise HTTPException(400, "Current password is incorrect")
    admin.password_hash = hash_password(data.new_password)
    audit(db, admin.id, "change_password", "admin", admin.id)
    db.commit()
    return {"message": "Password changed"}

@router.get("/dashboard")
def dashboard(db: Session = Depends(get_db), admin=Depends(get_current_admin)):
    count = lambda model, *filters: db.query(func.count(model.id)).filter(*filters).scalar()
    return {
      "total_links": count(Link), "active_links": count(Link, Link.is_active.is_(True)),
      "inactive_links": count(Link, Link.is_active.is_(False)),
      "total_credentials": count(LinkCredential),
      "active_credentials": count(LinkCredential, LinkCredential.is_active.is_(True)),
      "disabled_credentials": count(LinkCredential, LinkCredential.is_active.is_(False)),
      "total_login_attempts": count(AccessLog, AccessLog.event_type == "login"),
      "successful_logins": count(AccessLog, AccessLog.event_type == "login", AccessLog.status == "success"),
      "failed_logins": count(AccessLog, AccessLog.event_type == "login", AccessLog.status == "failed"),
      "recent_activity": [{"event": x.event_type, "status": x.status, "email": x.login_email,
                           "created_at": x.created_at.isoformat()} for x in
                          db.query(AccessLog).order_by(desc(AccessLog.created_at)).limit(8)]
    }

@router.get("/links")
def links(search: str = "", status: str = "all", db: Session = Depends(get_db), admin=Depends(get_current_admin)):
    q = db.query(Link)
    if search: q = q.filter(Link.name.ilike(f"%{search}%"))
    if status == "active": q = q.filter(Link.is_active.is_(True))
    if status == "inactive": q = q.filter(Link.is_active.is_(False))
    return [{"id": x.id, "name": x.name, "slug": x.slug, "url": x.url, "description": x.description,
             "category": x.category, "is_active": x.is_active, "credential_count": len(x.credentials),
             "created_at": x.created_at} for x in q.order_by(desc(Link.created_at)).all()]

@router.post("/links")
def create_link(data: LinkCreate, db: Session = Depends(get_db), admin=Depends(get_current_admin)):
    valid_url(data.url)
    base = slugify(data.name) or "link"
    slug = base
    while db.query(Link).filter_by(slug=slug).first(): slug = f"{base}-{secrets.token_hex(2)}"
    item = Link(name=data.name, slug=slug, url=data.url, description=data.description, category=data.category)
    db.add(item); db.flush()
    audit(db, admin.id, "create", "link", item.id); db.commit(); db.refresh(item)
    return {"id": item.id, "name": item.name, "slug": item.slug, "url": item.url, "is_active": item.is_active}

@router.put("/links/{link_id}")
def update_link(link_id: int, data: LinkUpdate, db: Session = Depends(get_db), admin=Depends(get_current_admin)):
    item = db.get(Link, link_id)
    if not item: raise HTTPException(404, "Link not found")
    values = data.model_dump(exclude_unset=True)
    if "url" in values: valid_url(values["url"])
    for k,v in values.items(): setattr(item, k, v)
    audit(db, admin.id, "update", "link", item.id); db.commit()
    return {"message": "Link updated"}

@router.delete("/links/{link_id}")
def delete_link(link_id: int, db: Session = Depends(get_db), admin=Depends(get_current_admin)):
    item = db.get(Link, link_id)
    if not item: raise HTTPException(404, "Link not found")
    audit(db, admin.id, "delete", "link", item.id); db.delete(item); db.commit()
    return {"message": "Link deleted"}

@router.get("/credentials")
def credentials(link_id: int | None = None, db: Session = Depends(get_db), admin=Depends(get_current_admin)):
    q = db.query(LinkCredential)
    if link_id: q = q.filter(LinkCredential.link_id == link_id)
    return [{"id": c.id, "link_id": c.link_id, "link_name": c.link.name, "email": c.email,
             "is_active": c.is_active, "expires_at": c.expires_at, "last_login": c.last_login,
             "created_at": c.created_at, "notes": c.notes} for c in q.order_by(desc(LinkCredential.created_at)).all()]

@router.post("/credentials")
def create_credential(data: CredentialCreate, db: Session = Depends(get_db), admin=Depends(get_current_admin)):
    link = db.get(Link, data.link_id)
    if not link: raise HTTPException(404, "Link not found")
    if not link.is_active: raise HTTPException(400, "Activate the link before assigning credentials")
    email = data.email or f"{slugify(link.name)[:18]}-{secrets.token_hex(3)}@access.local"
    if db.query(LinkCredential).filter(func.lower(LinkCredential.email) == email.lower()).first():
        raise HTTPException(409, "Email ID already exists")
    password = data.password or generate_password()
    item = LinkCredential(link_id=link.id, email=email.lower(), password_hash=hash_password(password),
                          expires_at=data.expires_at, notes=data.notes)
    db.add(item); db.flush(); audit(db, admin.id, "create", "credential", item.id); db.commit()
    return {"id": item.id, "email": item.email, "password": password, "link_id": link.id,
            "link_name": link.name, "message": "Save this password now; it cannot be retrieved later."}

@router.post("/credentials/{credential_id}/reset-password")
def reset_password(credential_id: int, data: ResetPassword, db: Session = Depends(get_db), admin=Depends(get_current_admin)):
    item = db.get(LinkCredential, credential_id)
    if not item: raise HTTPException(404, "Credential not found")
    password = data.password or generate_password()
    item.password_hash = hash_password(password)
    audit(db, admin.id, "reset_password", "credential", item.id); db.commit()
    return {"password": password, "message": "Save this password now; it cannot be retrieved later."}

@router.put("/credentials/{credential_id}/status")
def credential_status(credential_id: int, data: CredentialStatus, db: Session = Depends(get_db), admin=Depends(get_current_admin)):
    item = db.get(LinkCredential, credential_id)
    if not item: raise HTTPException(404, "Credential not found")
    item.is_active = data.is_active
    audit(db, admin.id, "set_status", "credential", item.id); db.commit()
    return {"message": "Status updated"}

@router.delete("/credentials/{credential_id}")
def delete_credential(credential_id: int, db: Session = Depends(get_db), admin=Depends(get_current_admin)):
    item = db.get(LinkCredential, credential_id)
    if not item: raise HTTPException(404, "Credential not found")
    audit(db, admin.id, "delete", "credential", item.id); db.delete(item); db.commit()
    return {"message": "Credential deleted"}

@router.get("/access-logs")
def access_logs(link_id: int | None = None, status: str = "", db: Session = Depends(get_db), admin=Depends(get_current_admin)):
    q = db.query(AccessLog)
    if link_id: q = q.filter(AccessLog.link_id == link_id)
    if status: q = q.filter(AccessLog.status == status)
    return [{"id": x.id, "credential_id": x.credential_id, "link_id": x.link_id, "email": x.login_email,
             "event_type": x.event_type, "status": x.status, "ip_address": x.ip_address,
             "user_agent": x.user_agent, "destination": x.destination, "created_at": x.created_at}
            for x in q.order_by(desc(AccessLog.created_at)).limit(1000).all()]

@router.get("/audit-logs")
def audit_logs(db: Session = Depends(get_db), admin=Depends(get_current_admin)):
    return [{"id": x.id, "admin_id": x.admin_id, "action": x.action, "entity_type": x.entity_type,
             "entity_id": x.entity_id, "created_at": x.created_at} for x in
            db.query(AuditLog).order_by(desc(AuditLog.created_at)).limit(1000).all()]

def csv_response(headers, rows, filename):
    output = io.StringIO(); writer = csv.writer(output); writer.writerow(headers); writer.writerows(rows)
    return StreamingResponse(iter([output.getvalue()]), media_type="text/csv",
                             headers={"Content-Disposition": f'attachment; filename="{filename}"'})

@router.get("/export/credentials")
def export_credentials(db: Session = Depends(get_db), admin=Depends(get_current_admin)):
    rows = [(c.link.name, c.email, c.is_active, c.created_at, c.expires_at, c.last_login)
            for c in db.query(LinkCredential).all()]
    return csv_response(["Link","Login Email","Active","Created","Expires","Last Login"], rows, "credentials.csv")

@router.get("/export/logs")
def export_logs(db: Session = Depends(get_db), admin=Depends(get_current_admin)):
    rows = [(x.link_id,x.credential_id,x.login_email,x.event_type,x.status,x.ip_address,x.created_at)
            for x in db.query(AccessLog).all()]
    return csv_response(["Link ID","Credential ID","Email","Event","Status","IP","Date"], rows, "access-logs.csv")
