"""Run real CPU inference after downloading the model; optionally prewarm the real catalog."""
import argparse
from app.services.embeddings import LocalEmbedder
from app.services.embedding_assets import DEFAULT_MODEL_DIR
from app.services.retrieval import rank

SAMPLES = [
    dict(id=1, name="Sơ mi linen", category="Áo", description="Thanh lịch, gọn gàng, vải linen thoáng, phù hợp môi trường công sở.", price=320000, active=True, image="", category_id=1, variants=[dict(id=1,size="M",color="Trắng",stock=4)]),
    dict(id=2, name="Áo thun chạy bộ", category="Áo", description="Thấm hút mồ hôi, thoải mái khi tập gym, thể thao.", price=210000, active=True, image="", category_id=1, variants=[dict(id=2,size="M",color="Đen",stock=5)]),
    dict(id=3, name="Áo khoác dạ", category="Áo khoác", description="Giữ ấm mùa lạnh, chất dày.", price=690000, active=True, image="", category_id=2, variants=[dict(id=3,size="L",color="Nâu",stock=2)]),
]

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--index", action="store_true", help="Tạo/cập nhật cache từ PostgreSQL thật (chỉ đọc catalog)")
    parser.add_argument("--question", default="Mặc gì đi làm ở văn phòng cho lịch sự?")
    args=parser.parse_args()
    # No database connection or secret needed for the standalone inference check.
    import numpy as np
    from pathlib import Path
    import tempfile
    from app.services.embeddings import EmbeddingIndex
    if args.index:
        from app.services.local_search import get_embedding_index
        from app.services.catalog import active_catalog
        from app.db.session import SessionLocal
        index=get_embedding_index()
        embedder=index.embedder
    else:
        embedder=LocalEmbedder(DEFAULT_MODEL_DIR)
    sample=embedder.encode(["trang phục đi làm", "quần áo thể thao"], query=True)
    assert sample.shape==(2,384), sample.shape
    assert np.allclose(np.linalg.norm(sample,axis=1),1,atol=1e-4)
    print("OK: model E5 CPU local, 384 chiều, vector chuẩn hóa.")
    with tempfile.TemporaryDirectory() as tmp:
        index_demo=EmbeddingIndex(embedder,Path(tmp)/"sample.sqlite3")
        picks,_,count=rank(args.question,SAMPLES,index_demo)
        print("Câu hỏi thử:",args.question)
        print("Xếp hạng trên 3 sản phẩm giả lập:")
        for i,p in enumerate(picks,1): print(f"  {i}. {p['name']} - {p['price']:,}đ")
        if not picks: print("  Không có mẫu phù hợp bộ lọc.")
    if args.index:
        with SessionLocal() as db:
            products=active_catalog(db)
            db.rollback()
        # Include all active products in the warm-up, even those currently out of stock.
        index.vectors(products,prune=True)
        print(f"OK: cache local đã cập nhật {len(products)} sản phẩm đang hoạt động.")
        print("Cache:",index.path)

if __name__=="__main__":
    main()
