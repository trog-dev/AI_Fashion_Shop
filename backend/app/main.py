from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from app.core.config import get_settings
from app.api import auth,shop,chat
app=FastAPI(title="FashionShop API",version="0.1.0")
directory=get_settings().upload_dir
directory.mkdir(parents=True,exist_ok=True)
app.mount("/media",StaticFiles(directory=directory),name="media")
app.include_router(auth.router)
app.include_router(shop.router)
app.include_router(chat.router)
@app.get("/health")
def health(): return {"status":"ok","service":"fashionshop"}
