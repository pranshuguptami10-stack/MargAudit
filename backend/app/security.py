from datetime import datetime, timedelta, timezone
from jose import jwt, JWTError
from pwdlib import PasswordHash
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from .config import settings
from .database import get_db
from .models import User, UserRole

password_hash=PasswordHash.recommended()
oauth2=OAuth2PasswordBearer(tokenUrl="/api/auth/token",auto_error=False)
def hash_password(value:str)->str: return password_hash.hash(value)
def verify_password(value:str,hashed:str)->bool: return password_hash.verify(value,hashed)
def create_token(user:User)->str:
    if len(settings.jwt_secret)<32: raise RuntimeError("JWT_SECRET must be set to at least 32 characters")
    return jwt.encode({"sub":str(user.id),"role":user.role.value,"exp":datetime.now(timezone.utc)+timedelta(minutes=settings.jwt_expire_minutes)},settings.jwt_secret,algorithm="HS256")
def current_user(token:str|None=Depends(oauth2),db:Session=Depends(get_db))->User:
    if not token: raise HTTPException(401,"Sign in is required",headers={"WWW-Authenticate":"Bearer"})
    try: payload=jwt.decode(token,settings.jwt_secret,algorithms=["HS256"]); uid=int(payload["sub"])
    except (JWTError,ValueError,KeyError): raise HTTPException(401,"Invalid or expired token")
    user=db.get(User,uid)
    if not user: raise HTTPException(401,"Account no longer exists")
    return user
def admin_user(user:User=Depends(current_user))->User:
    if user.role != UserRole.admin: raise HTTPException(403,"Administrator access required")
    return user
