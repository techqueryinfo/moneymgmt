"""
Creates (or promotes) a superadmin user.
Usage: python create_admin.py
"""

import uuid

from passlib.context import CryptContext

from app.core.database import SessionLocal
from app.modules.users.models import User

pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")

ADMIN_EMAIL    = "admin@moneymgmt.local"
ADMIN_PASSWORD = "Admin@1234"
ADMIN_NAME     = "Super Admin"


def run():
    db = SessionLocal()
    try:
        user = db.query(User).filter_by(email=ADMIN_EMAIL).first()
        if user:
            user.is_superadmin = True
            user.is_active = True
            db.commit()
            print(f"✓ Promoted existing user to superadmin: {ADMIN_EMAIL}")
        else:
            user = User(
                id=uuid.uuid4(),
                email=ADMIN_EMAIL,
                password_hash=pwd_ctx.hash(ADMIN_PASSWORD),
                full_name=ADMIN_NAME,
                timezone="Asia/Kolkata",
                currency="INR",
                is_active=True,
                is_superadmin=True,
            )
            db.add(user)
            db.commit()
            print(f"✓ Created superadmin user")

        print(f"  Email    : {ADMIN_EMAIL}")
        print(f"  Password : {ADMIN_PASSWORD}")
    finally:
        db.close()


if __name__ == "__main__":
    run()
