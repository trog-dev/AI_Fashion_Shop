"""Isolated API smoke test; requires pytest and httpx in backend environment."""
import os
os.environ.setdefault("JWT_SECRET_KEY","test-secret-not-for-deploy-"*3)
os.environ.setdefault("LLM_TOKEN","test-llm-not-for-deploy-"*3)
os.environ.setdefault("DATABASE_URL","sqlite://")
from fastapi.testclient import TestClient
from sqlalchemy import create_engine,select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.main import app
from app.db.session import get_db
from app.db.base import Base
from app.models import User,Variant
from app.core.security import hash_password
def test_checkout_and_permissions(tmp_path):
    engine=create_engine("sqlite://",connect_args={"check_same_thread":False},poolclass=StaticPool)
    Base.metadata.create_all(engine)
    factory=sessionmaker(bind=engine,expire_on_commit=False)
    def dependency():
        with factory() as db:yield db
    app.dependency_overrides[get_db]=dependency
    password="test-password-123456"
    with factory() as db:
        db.add(User(email="admin@example.com",full_name="Admin",role="admin",password_hash=hash_password(password)))
        db.commit()
    try:
        with TestClient(app) as c:
            def headers(email):
                r=c.post("/auth/login",data={"username":email,"password":password});assert r.status_code==200,r.text
                return {"Authorization":"Bearer "+r.json()["access_token"]}
            a=headers("admin@example.com")
            for email in ["customer@example.com","other@example.com"]:
                r=c.post("/auth/register",json={"email":email,"full_name":"Test","password":password});assert r.status_code==201,r.text
            b=headers("customer@example.com");other=headers("other@example.com")
            assert c.post("/categories",headers=b,json={"name":"Áo"}).status_code==403
            cat=c.post("/categories",headers=a,json={"name":"Áo"}).json()["id"]
            p=c.post("/products",headers=a,json={"name":"Áo thun","category_id":cat,"price":200000,"description":"Cotton","active":True});assert p.status_code==201,p.text
            pid=p.json()["id"]
            r=c.post(f"/products/{pid}/variants",headers=a,json={"size":"M","color":"Trắng","stock":3});assert r.status_code==201,r.text
            vid=r.json()["variants"][0]["id"]
            payload={"recipient":"Test","phone":"0900000000","address":"Test address","items":[{"variant_id":vid,"quantity":2}]}
            r=c.post("/orders",headers=b,json=payload);assert r.status_code==201,r.text
            o=r.json();assert o["total"]==400000
            assert c.post("/orders",headers=b,json=payload).status_code==409
            assert c.get("/orders",headers=other).json()==[]
            assert c.patch(f"/orders/{o['id']}",headers=other,json={"status":"cancelled"}).status_code==404
            assert c.patch(f"/orders/{o['id']}",headers=b,json={"status":"confirmed"}).status_code==409
            assert c.patch(f"/orders/{o['id']}",headers=b,json={"status":"cancelled"}).status_code==200
            with factory() as db:assert db.get(Variant,vid).stock==3
    finally:
        app.dependency_overrides.clear();engine.dispose()
