"""Pinned public model assets. Runtime never downloads files."""
from pathlib import Path
import hashlib

BACKEND = Path(__file__).resolve().parents[2]
DEFAULT_MODEL_DIR = BACKEND / "embedding_models" / "multilingual-e5-small"
DEFAULT_CACHE_PATH = BACKEND / ".embedding-cache" / "catalog.sqlite3"
REPO = "Xenova/multilingual-e5-small"
REVISION = "761b726dd34fb83930e26aab4e9ac3899aa1fa78"
# SHA-256 published on the model repository for these files.
ASSETS = {
    "onnx/model_quantized.onnx": "f80102d3f2a1229f387d3c81909990d8945513e347b0eab049f7de3c6f98c193",
    "tokenizer.json": "0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39",
}

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

def verify_assets(directory: Path) -> None:
    for relative, expected in ASSETS.items():
        path = Path(directory) / relative
        if not path.is_file() or sha256_file(path) != expected:
            raise ValueError(f"Thiếu hoặc sai checksum: {relative}. Hãy chạy python -m scripts.download_embedding.")
