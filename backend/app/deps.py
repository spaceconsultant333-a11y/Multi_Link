from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import decode_token
from app.models.entities import Admin

bearer = HTTPBearer(auto_error=False)

def get_current_admin(credentials: HTTPAuthorizationCredentials = Depends(bearer),
                      db: Session = Depends(get_db)):
    if not credentials:
        raise HTTPException(401, "Authentication required")
    payload = decode_token(credentials.credentials)
    if not payload or payload.get("type") != "admin":
        raise HTTPException(401, "Invalid or expired session")
    admin = db.get(Admin, int(payload["sub"]))
    if not admin or not admin.is_active:
        raise HTTPException(401, "Invalid or expired session")
    return admin
