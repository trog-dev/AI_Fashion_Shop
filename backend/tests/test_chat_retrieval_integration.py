"""Optional integration test with installed backend deps, SQLite DB and fake LLM/embeddings."""
import os
os.environ.setdefault("JWT_SECRET_KEY","test-secret-not-for-deploy-"*3)
os.environ.setdefault("LLM_TOKEN","test-llm-not-for-deploy-"*3)
os.environ.setdefault("DATABASE_URL","sqlite://")
import json
from io import BytesIO
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from app.db.base import Base
from app.models import Category, Product, Variant
from app.api import chat as endpoint
from app.services.catalog import active_catalog

class FakeSemantic:
    def scores(self,q,ps):
        return [1.0 if "linen" in x["name"].lower() else 0.2 for x in ps]

class ChatIntegration(TestCase):
    def test_live_catalog_edits_and_no_match(self):
        engine=create_engine("sqlite://")
        Base.metadata.create_all(engine)
        submitted=[]
        def open_fake(req, timeout):
            submitted.append(json.loads(req.data.decode("utf-8")))
            return BytesIO(b'{"answer":"OK - test only"}')
        try:
            with Session(engine,expire_on_commit=False) as db:
                c=Category(name="Áo");db.add(c);db.flush()
                p=Product(name="Sơ mi linen",category_id=c.id,description="Công sở",price=350000,active=True)
                db.add(p);db.flush()
                v=Variant(product_id=p.id,size="M",color="Trắng",stock=5)
                db.add(v);db.commit()
                shopper=SimpleNamespace(id=123456789)
                with patch.object(endpoint,"get_embedding_index",return_value=FakeSemantic()), \
                     patch.object(endpoint,"build_opener",return_value=SimpleNamespace(open=open_fake)), \
                     patch.object(endpoint,"last",{}):
                    q=endpoint.Question(question="Áo màu trắng size M dưới 400k")
                    result=endpoint.chat(q,db,shopper)
                    self.assertEqual(result["retrieval"]["mode"],"local-hybrid-e5")
                    self.assertEqual(submitted[-1]["catalog"][0]["price"],350000)
                    # Update live DB, no index rebuild requested.
                    db.get(Product,p.id).price=420000;db.commit()
                    endpoint.last.clear()
                    result=endpoint.chat(q,db,shopper)
                    self.assertEqual(result["products"],[])
                    self.assertEqual(len(submitted),1)  # no LLM call for impossible hard constraints
                    new=Product(name="Áo thun mới",category_id=c.id,description="Cotton mềm",price=250000,active=True)
                    db.add(new);db.flush()
                    db.add(Variant(product_id=new.id,size="M",color="Trắng",stock=2));db.commit()
                    endpoint.last.clear()
                    result=endpoint.chat(q,db,shopper)
                    self.assertEqual([x["id"] for x in result["products"]],[new.id])
                    self.assertEqual(submitted[-1]["catalog"][0]["price"],250000)
                    db.get(Product,new.id).active=False;db.commit()
                    self.assertNotIn(new.id,[x["id"] for x in active_catalog(db)])
        finally:
            engine.dispose()
