"""Generate local configuration without overwriting an existing .env."""
from pathlib import Path
from secrets import token_hex
root=Path(__file__).resolve().parent
path=root/".env"
if path.exists():raise SystemExit(".env đã tồn tại; không ghi đè.")
pw=token_hex(16)
path.write_text(f"POSTGRES_PASSWORD={pw}\nDATABASE_URL=postgresql+psycopg://fashion:{pw}@localhost:5440/fashion\nJWT_SECRET_KEY={token_hex(32)}\nLLM_TOKEN={token_hex(32)}\nLLM_URL=http://127.0.0.1:8010\nDOMAIN=localhost\n",encoding="utf-8")
print("Đã tạo .env bảo mật.")
