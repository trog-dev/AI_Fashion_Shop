from contextlib import asynccontextmanager
import os,hmac,threading,re
from dotenv import load_dotenv
from pydantic import BaseModel,Field
from fastapi import FastAPI,Header,HTTPException
from common import ROOT
from inference import LocalModel
load_dotenv(ROOT.parent/".env")
TOKEN=os.environ.get("LLM_TOKEN","")
if len(TOKEN)<32:raise RuntimeError("Cấu hình LLM_TOKEN trong .env")
ADAPTER_NAME=os.environ.get("FASHION_ADAPTER","fashion-adapter")
if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,100}",ADAPTER_NAME) or ADAPTER_NAME in {".",".."}:
    raise RuntimeError("Tên FASHION_ADAPTER không hợp lệ")
ADAPTER_PATH=ROOT/"models"/ADAPTER_NAME
lock=threading.Lock()
@asynccontextmanager
async def lifespan(app):
    app.state.model=LocalModel(adapter=True,adapter_path=ADAPTER_PATH)
    yield
app=FastAPI(title="FashionShop local trained LLM",lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)
class Input(BaseModel):
    question:str=Field(min_length=1,max_length=600)
    catalog:list[dict]=Field(max_length=6)
@app.get("/health")
def health():return {"status":"ready","adapter":ADAPTER_NAME}
@app.post("/generate")
def generate(body:Input,authorization:str=Header(default="")):
    if not hmac.compare_digest(authorization,"Bearer "+TOKEN):raise HTTPException(401)
    if not lock.acquire(blocking=False):raise HTTPException(429,"Model đang bận")
    try:return {"answer":app.state.model.answer(body.question,body.catalog)}
    except ValueError as e:raise HTTPException(422,str(e))
    finally:lock.release()
