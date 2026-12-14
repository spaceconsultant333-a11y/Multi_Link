from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from sqlalchemy import func

from app.core.config import settings
from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models import entities
from app.models.entities import Admin
from app.routes import admin, access

limiter = Limiter(key_func=get_remote_address, default_limits=["120/minute"])
app = FastAPI(title=settings.app_name, version="1.0.0")
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

origins = [x.strip() for x in settings.frontend_origins.split(",") if x.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)
app.include_router(admin.router)
app.include_router(access.router)


@app.on_event("startup")
def bootstrap_first_admin():
    """Create the first admin once, using deployment environment variables."""
    if not all([
        settings.bootstrap_admin_name,
        settings.bootstrap_admin_email,
        settings.bootstrap_admin_password,
    ]):
        return
    if len(settings.bootstrap_admin_password) < 12:
        raise RuntimeError("BOOTSTRAP_ADMIN_PASSWORD must be at least 12 characters")
    db = SessionLocal()
    try:
        admin_exists = db.query(Admin).first()
        if not admin_exists:
            db.add(Admin(
                name=settings.bootstrap_admin_name,
                email=settings.bootstrap_admin_email.lower().strip(),
                password_hash=hash_password(settings.bootstrap_admin_password),
            ))
            db.commit()
    finally:
        db.close()


@app.get("/")
def root():
    return {"name": settings.app_name, "status": "running"}


@app.get("/health")
def health():
    return {"status": "ok"}
