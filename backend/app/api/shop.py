from typing import Literal
from uuid import uuid4
from collections import Counter
from io import BytesIO
from PIL import Image, UnidentifiedImageError
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query
from pydantic import BaseModel, Field, ConfigDict
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.api.auth import current,staff
from app.core.config import get_settings
from app.db.session import get_db
from app.models import User, Category, Product, Variant, Order, OrderItem
router=APIRouter()
class Input(BaseModel):
    model_config=ConfigDict(extra="forbid",str_strip_whitespace=True)
class CategoryIn(Input):
    name:str=Field(min_length=1,max_length=80)
class ProductIn(Input):
    name:str=Field(min_length=1,max_length=180)
    category_id:int=Field(gt=0)
    description:str=Field(max_length=5000)
    price:int=Field(gt=0,le=100_000_000)
    active:bool=True
class VariantIn(Input):
    size:str=Field(min_length=1,max_length=20)
    color:str=Field(min_length=1,max_length=60)
    stock:int=Field(ge=0,le=1000000)
class CartItem(Input):
    variant_id:int=Field(gt=0)
    quantity:int=Field(gt=0,le=50)
class Checkout(Input):
    recipient:str=Field(min_length=1,max_length=150)
    phone:str=Field(min_length=7,max_length=30)
    address:str=Field(min_length=5,max_length=500)
    items:list[CartItem]=Field(min_length=1,max_length=30)
class Status(Input):
    status:Literal["confirmed","shipping","delivered","cancelled"]
def category(db,cid):
    c=db.get(Category,cid)
    if not c: raise HTTPException(404,"Không tìm thấy danh mục")
    return c
def product(db,pid):
    p=db.get(Product,pid)
    if not p: raise HTTPException(404,"Không tìm thấy sản phẩm")
    return p
def pv(db,p):
    vs=db.scalars(select(Variant).where(Variant.product_id==p.id).order_by(Variant.id)).all()
    return dict(id=p.id,name=p.name,category_id=p.category_id,category=category(db,p.category_id).name,description=p.description,price=p.price,image=p.image,active=p.active,variants=[dict(id=v.id,size=v.size,color=v.color,stock=v.stock) for v in vs])
def commit(db):
    try: db.commit()
    except IntegrityError:
        db.rollback();raise HTTPException(409,"Dữ liệu trùng hoặc đang được sử dụng")
@router.get("/categories")
def categories(db:Session=Depends(get_db)): return [dict(id=x.id,name=x.name) for x in db.scalars(select(Category).order_by(Category.name))]
@router.post("/categories",status_code=201)
def add_category(body:CategoryIn,db:Session=Depends(get_db),_=Depends(staff)):
    c=Category(name=body.name);db.add(c);commit(db);return dict(id=c.id,name=c.name)
@router.patch("/categories/{cid}")
def edit_category(cid:int,body:CategoryIn,db:Session=Depends(get_db),_=Depends(staff)):
    c=category(db,cid);c.name=body.name;commit(db);return dict(id=c.id,name=c.name)
@router.delete("/categories/{cid}")
def delete_category(cid:int,db:Session=Depends(get_db),_=Depends(staff)):
    db.delete(category(db,cid));commit(db);return {"ok":True}
@router.get("/products")
def list_products(q:str="",category_id:int|None=None,sort:Literal["new","price-asc","price-desc"]="new",db:Session=Depends(get_db)):
    query=select(Product).where(Product.active==True)
    if q.strip(): query=query.where(Product.name.ilike("%"+q[:100]+"%"))
    if category_id: query=query.where(Product.category_id==category_id)
    query=query.order_by({"new":Product.id.desc(),"price-asc":Product.price.asc(),"price-desc":Product.price.desc()}[sort])
    return [pv(db,p) for p in db.scalars(query.limit(200))]
@router.get("/manage/products")
def manage_products(db:Session=Depends(get_db),_=Depends(staff)): return [pv(db,p) for p in db.scalars(select(Product).order_by(Product.id.desc()))]
@router.post("/products",status_code=201)
def create_product(body:ProductIn,db:Session=Depends(get_db),_=Depends(staff)):
    category(db,body.category_id);p=Product(**body.model_dump());db.add(p);commit(db);return pv(db,p)
@router.patch("/products/{pid}")
def edit_product(pid:int,body:ProductIn,db:Session=Depends(get_db),_=Depends(staff)):
    p=product(db,pid);category(db,body.category_id)
    for k,v in body.model_dump().items(): setattr(p,k,v)
    commit(db);return pv(db,p)
@router.delete("/products/{pid}")
def archive_product(pid:int,db:Session=Depends(get_db),_=Depends(staff)):
    p=product(db,pid);p.active=False;commit(db);return {"ok":True}
@router.post("/products/{pid}/variants",status_code=201)
def add_variant(pid:int,body:VariantIn,db:Session=Depends(get_db),_=Depends(staff)):
    p=product(db,pid);db.add(Variant(product_id=pid,**body.model_dump()));commit(db);return pv(db,p)
@router.patch("/products/{pid}/variants/{vid}")
def edit_variant(pid:int,vid:int,body:VariantIn,db:Session=Depends(get_db),_=Depends(staff)):
    v=db.scalar(select(Variant).where(Variant.id==vid,Variant.product_id==pid).with_for_update())
    if not v: raise HTTPException(404,"Không tìm thấy biến thể")
    for k,value in body.model_dump().items(): setattr(v,k,value)
    commit(db);return pv(db,product(db,pid))
@router.delete("/products/{pid}/variants/{vid}")
def archive_variant(pid:int,vid:int,db:Session=Depends(get_db),_=Depends(staff)):
    v=db.scalar(select(Variant).where(Variant.id==vid,Variant.product_id==pid).with_for_update())
    if not v: raise HTTPException(404,"Không tìm thấy biến thể")
    if db.scalar(select(OrderItem.id).where(OrderItem.variant_id==vid).limit(1)) is not None: raise HTTPException(409,"Biến thể đã có đơn hàng. Hãy chỉnh tồn kho về 0.")
    db.delete(v);commit(db);return pv(db,product(db,pid))
@router.post("/products/{pid}/image")
def image(pid:int,file:UploadFile=File(...),db:Session=Depends(get_db),_=Depends(staff)):
    p=product(db,pid);raw=file.file.read(5*1024*1024+1)
    if len(raw)>5*1024*1024: raise HTTPException(413,"Tối đa 5 MB")
    try:
        img=Image.open(BytesIO(raw))
        if img.width*img.height>16_000_000: raise ValueError("Too large")
        img.thumbnail((1400,1400));img=img.convert("RGB")
    except (UnidentifiedImageError,ValueError,OSError,Image.DecompressionBombError): raise HTTPException(422,"Ảnh không hợp lệ")
    path=get_settings().upload_dir;path.mkdir(parents=True,exist_ok=True)
    name=uuid4().hex+".jpg";img.save(path/name,"JPEG",quality=87)
    p.image="/media/"+name;commit(db);return pv(db,p)
def ov(db,o):
    items=db.scalars(select(OrderItem).where(OrderItem.order_id==o.id)).all()
    return dict(id=o.id,user_id=o.user_id,recipient=o.recipient,phone=o.phone,address=o.address,status=o.status,total=o.total,created_at=o.created_at,items=[dict(title=i.title,quantity=i.quantity,unit_price=i.unit_price) for i in items])
@router.post("/orders",status_code=201)
def checkout(body:Checkout,db:Session=Depends(get_db),u:User=Depends(current)):
    if u.role!="customer": raise HTTPException(403,"Đăng nhập tài khoản khách hàng")
    counts=Counter()
    for item in body.items: counts[item.variant_id]+=item.quantity
    if any(n>50 for n in counts.values()): raise HTTPException(422,"Tối đa 50 mỗi biến thể")
    items=[];total=0
    for vid,n in sorted(counts.items()):
        v=db.scalar(select(Variant).where(Variant.id==vid).with_for_update())
        if not v: raise HTTPException(409,"Sản phẩm không còn bán")
        p=product(db,v.product_id)
        if not p.active or v.stock<n: raise HTTPException(409,"Không đủ tồn kho: "+p.name)
        total+=p.price*n
        items.append((v,p,n))
    if total>2_000_000_000: raise HTTPException(422,"Tổng đơn hàng quá lớn")
    o=Order(user_id=u.id,recipient=body.recipient,phone=body.phone,address=body.address,total=total)
    db.add(o);db.flush()
    for v,p,n in items:
        v.stock-=n;db.add(OrderItem(order_id=o.id,variant_id=v.id,title=f"{p.name} / {v.color} / {v.size}",quantity=n,unit_price=p.price))
    commit(db);return ov(db,o)
@router.get("/orders")
def orders(db:Session=Depends(get_db),u:User=Depends(current)):
    q=select(Order).order_by(Order.id.desc())
    if u.role=="customer": q=q.where(Order.user_id==u.id)
    return [ov(db,o) for o in db.scalars(q)]
@router.patch("/orders/{oid}")
def status(oid:int,body:Status,db:Session=Depends(get_db),u:User=Depends(current)):
    o=db.scalar(select(Order).where(Order.id==oid).with_for_update())
    if not o or (u.role=="customer" and o.user_id!=u.id): raise HTTPException(404,"Không tìm thấy đơn")
    allowed={"pending":{"confirmed","cancelled"},"confirmed":{"shipping","cancelled"},"shipping":{"delivered"}}
    if body.status not in allowed.get(o.status,set()) or (u.role=="customer" and not (o.status=="pending" and body.status=="cancelled")): raise HTTPException(409,"Không thể chuyển trạng thái")
    if body.status=="cancelled":
        for i in db.scalars(select(OrderItem).where(OrderItem.order_id==oid).order_by(OrderItem.variant_id)):
            v=db.scalar(select(Variant).where(Variant.id==i.variant_id).with_for_update());v.stock+=i.quantity
    o.status=body.status;commit(db);return ov(db,o)
@router.get("/stats")
def stats(db:Session=Depends(get_db),_=Depends(staff)):
    return dict(products=db.scalar(select(func.count(Product.id)).where(Product.active==True)),orders=db.scalar(select(func.count(Order.id))),pending=db.scalar(select(func.count(Order.id)).where(Order.status=="pending")),revenue=db.scalar(select(func.coalesce(func.sum(Order.total),0)).where(Order.status=="delivered")))
