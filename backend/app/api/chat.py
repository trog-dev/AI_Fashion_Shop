import json, logging, time, threading
from urllib.request import Request, urlopen, ProxyHandler, build_opener
from urllib.error import URLError
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.api.auth import current
from app.core.config import get_settings
from app.db.session import get_db
from app.models import User
from app.services.catalog import active_catalog
from app.services.local_search import get_embedding_index
from app.services.embeddings import EmbeddingError
from app.services.retrieval import rank, context_for
router=APIRouter()
gate=threading.BoundedSemaphore(1)
last={}
lock=threading.Lock()
logger=logging.getLogger(__name__)
class Question(BaseModel):
    question:str=Field(min_length=1,max_length=600)
@router.post("/chat")
def chat(body:Question,db:Session=Depends(get_db),u:User=Depends(current)):
    now=time.monotonic()
    with lock:
        for k,t in list(last.items()):
            if now-t>60: last.pop(k,None)
        if now-last.get(u.id,-100)<4: raise HTTPException(429,"Vui lòng đợi vài giây")
        if len(last)>10000: raise HTTPException(503,"Đang quá tải")
        last[u.id]=now
    if not gate.acquire(blocking=False): raise HTTPException(429,"Chatbot đang xử lý câu hỏi khác")
    try:
        # A single live snapshot of the database; no 500-item cutoff or N+1 queries.
        products=active_catalog(db)
        db.rollback()  # Release PostgreSQL before CPU embedding/model generation.
        try:
            index=get_embedding_index()
            picks,constraints,candidate_count=rank(body.question,products,index)
            data=context_for(picks,constraints)
        except EmbeddingError as e:
            logger.warning("Local embedding unavailable: %s", e, exc_info=True)
            raise HTTPException(503,"Embedding local chưa sẵn sàng. Chạy scripts.download_embedding và scripts.check_embedding trong backend.") from e
        retrieval=dict(mode="local-hybrid-e5",matched_products=candidate_count,returned_products=len(picks))
        if not picks:
            answer=("Hiện chưa có sản phẩm đang bán và còn hàng đáp ứng các điều kiện bạn hỏi. "
                    "Bạn muốn thử mức giá, size hoặc màu khác không?" if constraints.hard else
                    "Hiện chưa có sản phẩm còn hàng phù hợp để giới thiệu. Bạn có thể hỏi mình về cách phối đồ.")
            # Only short-circuit hard constraints to avoid misleading alternatives.
            if constraints.hard:
                return dict(answer=answer,products=[],model="local-filter",retrieval={**retrieval,"mode":"local-filter-no-match"})
        # Empty catalog is safe for general styling advice; existing system prompt forbids invented products.
        s=get_settings()
        req=Request(s.llm_url.rstrip("/")+"/generate",json.dumps({"question":body.question,"catalog":data},ensure_ascii=False).encode(),headers={"Content-Type":"application/json","Authorization":"Bearer "+s.llm_token},method="POST")
        try:
            with build_opener(ProxyHandler({})).open(req,timeout=120) as r:
                result=json.load(r)
            answer=result["answer"]
            if not isinstance(answer,str): raise ValueError()
        except (URLError,TimeoutError,ValueError,KeyError): raise HTTPException(503,"LLM chưa sẵn sàng. Hãy chạy máy chủ mô hình đã huấn luyện.")
        return dict(answer=answer,products=picks,model="local-finetuned",retrieval=retrieval)
    finally: gate.release()
