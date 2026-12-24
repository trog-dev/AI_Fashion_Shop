"""One-time installation of pinned model files; no inference APIs."""
from pathlib import Path
import argparse
import hashlib
from urllib.request import Request, urlopen
from app.services.embedding_assets import DEFAULT_MODEL_DIR, REPO, REVISION, ASSETS, sha256_file, verify_assets

def download(directory: Path) -> None:
    for relative, expected in ASSETS.items():
        target = directory / relative
        if target.is_file() and sha256_file(target) == expected:
            print(f"Đã có: {relative}")
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        temp = target.with_name(target.name + ".part")
        url = f"https://huggingface.co/{REPO}/resolve/{REVISION}/{relative}"
        print(f"Đang tải {relative}...", flush=True)
        request = Request(url, headers={"User-Agent": "FashionShop-local-embedding/1.0"})
        sha = hashlib.sha256()
        size = 0
        marked = 0
        try:
            with urlopen(request, timeout=120) as response, temp.open("wb") as f:
                while block := response.read(1024*1024):
                    sha.update(block)
                    f.write(block)
                    size += len(block)
                    if size // (10*1024*1024) > marked:
                        marked = size // (10*1024*1024)
                        print(f"  {size/1024/1024:.0f} MiB", flush=True)
            if sha.hexdigest() != expected:
                raise ValueError(f"Checksum không khớp: {relative}")
            temp.replace(target)
        except BaseException:
            temp.unlink(missing_ok=True)
            raise
    verify_assets(directory)
    print(f"Đã cài embedding local tại: {directory}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model-dir", type=Path, default=DEFAULT_MODEL_DIR)
    args = parser.parse_args()
    download(args.model_dir.resolve())
