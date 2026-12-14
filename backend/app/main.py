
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


limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["120/minute"]
)

app = FastAPI(
    title=settings.app_name,
    version="1.0.0"
)

app.state.limiter = limiter
app.add_exception_handler(
    RateLimitExceeded,
    _rate_limit_exceeded_handler
)


# Frontend CORS configuration
origins = [
    x.strip()
    for x in settings.frontend_origins.split(",")
    if x.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


# API routes
app.include_router(admin.router)
app.include_router(access.router)


@app.on_event("startup")
def bootstrap_first_admin():
    """
    Create the first administrator or reset the password
    of an existing administrator using Render environment variables.
    """

    if not all([
        settings.bootstrap_admin_name,
        settings.bootstrap_admin_email,
        settings.bootstrap_admin_password,
    ]):
        print("Admin bootstrap skipped: environment variables missing.")
        return

    if len(settings.bootstrap_admin_password) < 12:
        raise RuntimeError(
            "BOOTSTRAP_ADMIN_PASSWORD must be at least 12 characters."
        )

    db = SessionLocal()

    try:
        email = settings.bootstrap_admin_email.lower().strip()

        admin_user = (
            db.query(Admin)
            .filter(func.lower(Admin.email) == email)
            .first()
        )

        if admin_user is not None:

            if settings.bootstrap_admin_reset_password:
                admin_user.name = settings.bootstrap_admin_name
                admin_user.password_hash = hash_password(
                    settings.bootstrap_admin_password
                )
                admin_user.is_active = True

                db.commit()

                print(
                    f"Administrator password reset successfully: {email}"
                )
            else:
                print(
                    "Administrator already exists. "
                    "Password was not changed."
                )

        elif db.query(Admin).first() is None:

            new_admin = Admin(
                name=settings.bootstrap_admin_name,
                email=email,
                password_hash=hash_password(
                    settings.bootstrap_admin_password
                ),
                is_active=True,
            )

            db.add(new_admin)
            db.commit()

            print(
                f"First administrator created successfully: {email}"
            )

        else:
            print(
                "Admin bootstrap skipped: another administrator "
                "already exists with a different email."
            )

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


@app.get("/")
def root():
    return {
        "name": settings.app_name,
        "status": "running"
    }


@app.get("/health")
def health():
    return {
        "status": "ok"
    }
