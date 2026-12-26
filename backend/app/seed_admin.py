import sys
from sqlalchemy import select
from .config import settings
from .database import SessionLocal
from .models import User,UserRole
from .security import hash_password

def main():
    if len(sys.argv)>1: email,password=sys.argv[1],sys.argv[2]
    else: email,password=settings.admin_email,settings.admin_password
    if not password or password=="change-this-admin-password": raise SystemExit("Set ADMIN_PASSWORD in .env or pass email and password arguments.")
    db=SessionLocal()
    try:
        user=db.scalar(select(User).where(User.email==email))
        if user: user.role=UserRole.admin;user.password_hash=hash_password(password)
        else: db.add(User(email=email,name="MargAudit Administrator",password_hash=hash_password(password),role=UserRole.admin))
        db.commit();print(f"Administrator ready: {email}")
    finally:db.close()
if __name__=="__main__":main()
