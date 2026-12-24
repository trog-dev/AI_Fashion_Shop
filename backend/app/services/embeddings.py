"""Local CPU-only multilingual E5 embedding + disposable SQLite vector cache."""
from __future__ import annotations
from contextlib import closing
from pathlib import Path
import hashlib
import sqlite3
import threading
import unicodedata
from .embedding_assets import verify_assets, REVISION, ASSETS

DIM = 384
MAX_TOKENS = 256
BATCH_SIZE = 8
# Bump whenever the passage template, pooling, normalization or truncation changes.
INDEX_VERSION = "e5-cpu-int8-v1-passage-v1"

class EmbeddingError(RuntimeError):
    pass

class LocalEmbedder:
    def __init__(self, model_dir: Path, threads: int = 2):
        try:
            import numpy as np
            import onnxruntime as ort
            from tokenizers import Tokenizer
        except ImportError as exc:
            raise EmbeddingError("Chưa cài thư viện embedding. Chạy pip install -r requirements-embedding.txt.") from exc
        self.np = np
        self.model_dir = Path(model_dir)
        try:
            verify_assets(self.model_dir)
            self.tokenizer = Tokenizer.from_file(str(self.model_dir / "tokenizer.json"))
            pad_id = self.tokenizer.token_to_id("<pad>")
            if pad_id is None:
                raise ValueError("Tokenizer thiếu <pad>")
            self.tokenizer.enable_truncation(max_length=MAX_TOKENS)
            self.tokenizer.enable_padding(pad_id=pad_id, pad_token="<pad>")
            options = ort.SessionOptions()
            options.intra_op_num_threads = max(1, min(int(threads), 8))
            options.inter_op_num_threads = 1
            options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
            self.session = ort.InferenceSession(
                str(self.model_dir / "onnx/model_quantized.onnx"),
                sess_options=options,
                providers=["CPUExecutionProvider"],
            )
            self.input_names = {i.name for i in self.session.get_inputs()}
            outputs = self.session.get_outputs()
            self.output_name = next(
                (o.name for o in outputs if o.name == "last_hidden_state"),
                None,
            ) or next((o.name for o in outputs if len(o.shape) == 3), None)
            if not self.output_name or not {"input_ids", "attention_mask"} <= self.input_names:
                raise ValueError("Cấu trúc ONNX không đúng với E5")
        except Exception as exc:
            raise EmbeddingError("Không mở được model embedding local. Kiểm tra file model và chạy scripts.check_embedding.") from exc
        self.key = f"{REVISION}:{ASSETS['onnx/model_quantized.onnx']}:{INDEX_VERSION}:{MAX_TOKENS}"
        self._lock = threading.RLock()

    def encode(self, texts: list[str], *, query: bool = False):
        """E5 requires query:/passage: prefixes, attention-mask mean pooling, L2 normalization."""
        np = self.np
        if not texts:
            return np.empty((0, DIM), dtype=np.float32)
        result = []
        prefix = "query: " if query else "passage: "
        try:
            with self._lock:
                for start in range(0, len(texts), BATCH_SIZE):
                    enc = self.tokenizer.encode_batch([
                        prefix + unicodedata.normalize("NFC", t)
                        for t in texts[start:start + BATCH_SIZE]
                    ])
                    ids = np.array([e.ids for e in enc], dtype=np.int64)
                    mask = np.array([e.attention_mask for e in enc], dtype=np.int64)
                    values = {
                        "input_ids": ids,
                        "attention_mask": mask,
                        "token_type_ids": np.array([e.type_ids for e in enc], dtype=np.int64),
                    }
                    feeds = {name: values[name] for name in self.input_names}
                    hidden = np.asarray(self.session.run([self.output_name], feeds)[0], dtype=np.float32)
                    if hidden.shape != (len(enc), ids.shape[1], DIM):
                        raise ValueError(f"Kích thước embedding bất thường: {hidden.shape}")
                    weights = mask[..., None].astype(np.float32)
                    pooled = (hidden * weights).sum(axis=1) / np.maximum(weights.sum(axis=1), 1)
                    norms = np.linalg.norm(pooled, axis=1, keepdims=True)
                    if not np.isfinite(pooled).all() or (norms < 1e-8).any():
                        raise ValueError("Embedding không hợp lệ")
                    result.append(np.asarray(pooled / norms, dtype=np.float32))
        except Exception as exc:
            raise EmbeddingError("Model embedding gặp lỗi khi tạo vector. Chạy scripts.check_embedding để kiểm tra.") from exc
        return np.concatenate(result, axis=0)

def passage(product: dict) -> str:
    # Never embed prices or stock counts: live structured filtering handles those.
    # A changed title, category, description, or size/color listing invalidates this product's cache.
    sizes = ", ".join(sorted({v["size"] for v in product["variants"]}))
    colors = ", ".join(sorted({v["color"] for v in product["variants"]}))
    text = (
        f"Sản phẩm: {product['name']}. Danh mục: {product['category']}. "
        f"Kích thước: {sizes[:160]}. Màu sắc: {colors[:240]}. "
        f"Mô tả: {product['description'][:1000]}"
    )
    return unicodedata.normalize("NFC", text)

class EmbeddingIndex:
    """Cache only product vectors, not customer questions. PostgreSQL remains source of truth."""
    def __init__(self, embedder, path: Path):
        self.embedder = embedder
        self.path = Path(path)
        self._lock = threading.RLock()
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise EmbeddingError("Không tạo được thư mục cache embedding.") from exc

    def vectors(self, products: list[dict], *, prune: bool = False):
        import numpy as np
        if not products and not prune:
            return np.empty((0, DIM), dtype=np.float32)
        with self._lock:
            try:
                with closing(sqlite3.connect(self.path, timeout=20)) as db:
                    db.execute("CREATE TABLE IF NOT EXISTS vectors (product_id INTEGER PRIMARY KEY, fingerprint TEXT NOT NULL, vector BLOB NOT NULL)")
                    rows = {
                        pid: (fp, raw) for pid, fp, raw in
                        db.execute("SELECT product_id,fingerprint,vector FROM vectors")
                    }
                    # Do not hold a SQLite write transaction while running model inference.
                    db.commit()
                    ids = {int(p["id"]) for p in products}
                    texts = [passage(p) for p in products]
                    keys = [
                        hashlib.sha256((self.embedder.key + "\0" + t).encode("utf-8")).hexdigest()
                        for t in texts
                    ]
                    vectors = [None] * len(products)
                    pending = []
                    for i, p in enumerate(products):
                        hit = rows.get(int(p["id"]))
                        if hit and hit[0] == keys[i] and len(hit[1]) == DIM * 4:
                            vec = np.frombuffer(hit[1], dtype="<f4").copy()
                            if np.isfinite(vec).all() and abs(float(np.linalg.norm(vec)) - 1.0) < 0.01:
                                vectors[i] = vec
                                continue
                        pending.append(i)
                    if pending:
                        fresh = self.embedder.encode([texts[i] for i in pending], query=False)
                        if fresh.shape != (len(pending), DIM) or not np.isfinite(fresh).all():
                            raise EmbeddingError("Vector sản phẩm không đúng định dạng.")
                        updates = []
                        for j, i in enumerate(pending):
                            vector = np.asarray(fresh[j], dtype="<f4")
                            vectors[i] = vector
                            updates.append((int(products[i]["id"]), keys[i], vector.tobytes()))
                        db.executemany(
                            "INSERT INTO vectors(product_id,fingerprint,vector) VALUES(?,?,?) "
                            "ON CONFLICT(product_id) DO UPDATE SET fingerprint=excluded.fingerprint,vector=excluded.vector",
                            updates,
                        )
                    if prune:
                        # Prune only from a full, unfiltered catalog snapshot.
                        db.executemany("DELETE FROM vectors WHERE product_id=?", [(pid,) for pid in rows.keys()-ids])
                    db.commit()
                    return np.stack(vectors).astype(np.float32) if vectors else np.empty((0, DIM), dtype=np.float32)
            except (OSError, sqlite3.Error) as exc:
                raise EmbeddingError("Không đọc/ghi được cache embedding local. Kiểm tra thư mục .embedding-cache.") from exc

    def scores(self, question: str, products: list[dict]) -> list[float]:
        if not products:
            return []
        matrix = self.vectors(products)
        query_vector = self.embedder.encode([question], query=True)[0]
        return (matrix @ query_vector).tolist()
