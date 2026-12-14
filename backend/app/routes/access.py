from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timezone, timedelta
from app.core.database import get_db
from app.core.config import settings
from app.core.security import *
from app.models.entities import *
from app.schemas import UserLogin

router = APIRouter(prefix="/api/access", tags=["link access"])

def record(db, link, credential, email, status, request, event="login", destination=None):
    db.add(AccessLog(credential_id=credential.id if credential else None, link_id=link.id if link else None,
        login_email=email, event_type=event, status=status,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent","")[:500], destination=destination))

@router.get("/{slug}")
def link_info(slug: str, db: Session = Depends(get_db)):
    link = db.query(Link).filter_by(slug=slug, is_active=True).first()
    if not link: raise HTTPException(404, "This access page is unavailable")
    return {"name": link.name, "slug": link.slug, "description": link.description}

@router.post("/{slug}/login")
def link_login(slug: str, data: UserLogin, request: Request, db: Session = Depends(get_db)):
    link = db.query(Link).filter_by(slug=slug).first()
    email = data.email.lower()
    credential = None
    if link and link.is_active:
        credential = db.query(LinkCredential).filter(
            LinkCredential.link_id == link.id,
            func.lower(LinkCredential.email) == email
        ).first()
    valid = bool(link and link.is_active and credential and credential.is_active
                 and (not credential.expires_at or credential.expires_at > datetime.now(timezone.utc))
                 and verify_password(data.password, credential.password_hash))
    record(db, link, credential, email, "success" if valid else "failed", request)
    if not valid:
        db.commit()
        raise HTTPException(401, "Invalid credentials or access unavailable")
    now = datetime.now(timezone.utc)
    credential.last_login = now
    token = create_token(f"{link.id}:{credential.id}", "link", settings.access_session_hours * 60)
    db.add(LoginSession(credential_id=credential.id, link_id=link.id, token_hash=token_fingerprint(token),
                        expires_at=now + timedelta(hours=settings.access_session_hours)))
    db.commit()
    return {"access_token": token, "token_type": "bearer", "destination": link.url,
            "link_name": link.name, "expires_in": settings.access_session_hours * 3600}

@router.get("/{slug}/verify")
def verify_access(slug: str, request: Request, db: Session = Depends(get_db)):
    auth = request.headers.get("authorization","")
    token = auth.removeprefix("Bearer ").strip()
    payload = decode_token(token) if token else None
    link = db.query(Link).filter_by(slug=slug, is_active=True).first()
    if not payload or payload.get("type") != "link" or not link:
        raise HTTPException(401, "Session invalid")
    try: link_id, credential_id = map(int, payload["sub"].split(":"))
    except Exception: raise HTTPException(401, "Session invalid")
    session = db.query(LoginSession).filter_by(token_hash=token_fingerprint(token),
        link_id=link.id, credential_id=credential_id, revoked_at=None).first()
    credential = db.get(LinkCredential, credential_id)
    if not session or link_id != link.id or not credential or credential.link_id != link.id or not credential.is_active:
        raise HTTPException(401, "Session invalid")
    if session.expires_at <= datetime.now(timezone.utc): raise HTTPException(401, "Session expired")
    return {"valid": True, "destination": link.url, "link_name": link.name}

@router.post("/{slug}/logout")
def logout(slug: str, request: Request, db: Session = Depends(get_db)):
    token = request.headers.get("authorization","").removeprefix("Bearer ").strip()
    if token:
        session = db.query(LoginSession).filter_by(token_hash=token_fingerprint(token)).first()
        if session and session.revoked_at is None:
            session.revoked_at = datetime.now(timezone.utc)
            db.add(AccessLog(credential_id=session.credential_id, link_id=session.link_id,
                event_type="logout", status="success",
                ip_address=request.client.host if request.client else None,
                user_agent=request.headers.get("user-agent","")[:500]))
            db.commit()
    return {"message": "Logged out"}
