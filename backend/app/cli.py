import argparse
from app.core.database import Base, engine, SessionLocal
from app.core.security import hash_password
from app.models.entities import Admin

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--name", required=True)
    parser.add_argument("--email", required=True)
    parser.add_argument("--password", required=True)
    args = parser.parse_args()
    if len(args.password) < 12: raise SystemExit("Password must be at least 12 characters")
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.query(Admin).filter_by(email=args.email.lower()).first():
            raise SystemExit("Admin email already exists")
        db.add(Admin(name=args.name, email=args.email.lower(), password_hash=hash_password(args.password)))
        db.commit()
        print("Admin created successfully.")
    finally: db.close()

if __name__ == "__main__": main()
