from typing import Literal
import jwt
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel, Field, ConfigDict, field_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.core.config import get_settings
from app.core.security import hash_password, verify_password, create_access_token
from app.db.session import get_db
from app.models.user import User
router=APIRouter(prefix="/auth")
oauth=OAuth2PasswordBearer(tokenUrl="/auth/login")
class Account(BaseModel):
    model_config=ConfigDict(str_strip_whitespace=True,extra="forbid")
    email:str=Field(min_length=3,max_length=255)
    full_name:str=Field(min_length=1,max_length=150)
    password:str=Field(min_length=12,max_length=128)
    @field_validator("email")
    @classmethod
    def email_ok(cls,v):
        if len(v.split("@"))!=2 or not all(v.split("@")) or any(c.isspace() for c in v): raise ValueError("Email không hợp lệ")
        return v.lower()
class AdminAccount(Account):
    role:Literal["admin","staff","customer"]="customer"
class AccountEdit(BaseModel):
    full_name:str=Field(min_length=1,max_length=150)
    role:Literal["admin","staff","customer"]
    is_active:bool
def view(u):
    return dict(id=u.id,email=u.email,full_name=u.full_name,role=u.role,is_active=u.is_active)
def current(token:str=Depends(oauth),db:Session=Depends(get_db)):
    try:
        payload=jwt.decode(token,get_settings().jwt_secret_key,algorithms=["HS256"])
        u=db.get(User,int(payload["sub"]))
    except (jwt.InvalidTokenError,KeyError,ValueError,TypeError):
        u=None
    if u is None or not u.is_active: raise HTTPException(401,"Phiên đăng nhập không hợp lệ")
    return u
def staff(u:User=Depends(current)):
    if u.role not in {"admin","staff"}: raise HTTPException(403,"Không có quyền")
    return u
def admin(u:User=Depends(current)):
    if u.role!="admin": raise HTTPException(403,"Không có quyền")
    return u
def add(db,body,role):
    u=User(email=body.email,full_name=body.full_name,password_hash=hash_password(body.password),role=role)
    db.add(u)
    try: db.commit()
    except IntegrityError:
        db.rollback();raise HTTPException(409,"Email đã tồn tại")
    return view(u)
@router.post("/register",status_code=201)
def register(body:Account,db:Session=Depends(get_db)): return add(db,body,"customer")
@router.post("/login")
def login(body:OAuth2PasswordRequestForm=Depends(),db:Session=Depends(get_db)):
    u=db.scalar(select(User).where(User.email==body.username.strip().lower()))
    if not u or not u.is_active or not verify_password(body.password,u.password_hash): raise HTTPException(401,"Email hoặc mật khẩu không đúng")
    return {"access_token":create_access_token(u.id),"token_type":"bearer"}
@router.get("/me")
def me(u:User=Depends(current)): return view(u)
@router.get("/users")
def users(db:Session=Depends(get_db),u:User=Depends(admin)): return [view(x) for x in db.scalars(select(User).order_by(User.id))]
@router.post("/users",status_code=201)
def create(body:AdminAccount,db:Session=Depends(get_db),u:User=Depends(admin)): return add(db,body,body.role)
@router.patch("/users/{uid}")
def edit(uid:int,body:AccountEdit,db:Session=Depends(get_db),u:User=Depends(admin)):
    target=db.get(User,uid)
    if not target: raise HTTPException(404,"Không tìm thấy")
    if target.id==u.id and (body.role!="admin" or not body.is_active): raise HTTPException(409,"Không thể tự khóa hoặc hạ quyền")
    for k,v in body.model_dump().items(): setattr(target,k,v)
    db.commit();return view(target)
