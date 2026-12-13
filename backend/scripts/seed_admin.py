import getpass

from sqlalchemy import select

from app.core.database import SessionLocal
from app.models import Role, User
from app.security.password import hash_password

db = SessionLocal()
try:
    email = input("Admin email: ").strip().lower()
    if db.scalar(select(User).where(User.email == email)):
        print("Is email ka user already hai")
    else:
        password = getpass.getpass("Admin password (min 8 characters): ")
        admin_role = db.scalar(select(Role).where(Role.name == "admin"))
        db.add(User(name="Admin", email=email,
                    password_hash=hash_password(password), role_id=admin_role.id))
        db.commit()
        print("Admin created")
finally:
    db.close()
