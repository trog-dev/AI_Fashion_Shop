<div align="center">
  <img src="frontend/public/brand-mark.png" alt="Mộc Studio logo" width="88">
  <h1>AI Fashion Shop — Mộc Studio</h1>
  <p><strong>AI-powered fashion e-commerce with a locally fine-tuned LLM and semantic retrieval.</strong></p>
  <p>QLoRA · Hybrid RAG · Local Embeddings · Full-stack E-commerce</p>
  <p>
    <a href="#features">Features</a> ·
    <a href="#architecture">Architecture</a> ·
    <a href="#tech-stack">Tech Stack</a> ·
    <a href="#getting-started">Getting Started</a> ·
    <a href="#model-training">Model Training</a>
  </p>
</div>

![Mộc Studio editorial collection artwork](frontend/public/images/editorial-hero.webp)

*Editorial artwork used in the storefront.*

## Overview

**AI Fashion Shop** is a full-stack fashion e-commerce application developed from an independent adaptation of UniPortal. It combines a modern storefront, inventory and order management, and a Vietnamese-language shopping assistant.

The assistant uses **Qwen2.5-1.5B-Instruct**, fine-tuned locally with QLoRA, together with a CPU-based **Multilingual E5-small** embedding model and a hybrid retrieval pipeline. It retrieves current product information from PostgreSQL instead of memorizing changing prices or stock levels in model weights.

**No external AI inference APIs are used.** Public pretrained model weights are downloaded once; subsequent embedding and LLM inference run on a machine or server controlled by the project owner. The backend communicates with the LLM through an internal HTTP endpoint.

This repository contains source code and training examples, not private model weights, secrets, or customer data. It uses its own database and does not modify the original UniPortal project.

<a id="features"></a>
## Features

| Customer | Store staff | Administrator |
| --- | --- | --- |
| Browse categories and products | Manage categories and products | All staff functions |
| Search, sort, and filter by price | Upload product images | Create and manage user accounts |
| Choose size, color, and quantity | Manage variants and stock | Update roles and account status |
| Add products to cart and place COD orders | Confirm and update order status | View sales and order statistics |
| Track and cancel eligible orders | Hide products while preserving order history | Manage access permissions |
| Ask the AI fashion assistant | View customer orders | Maintain the product catalog |

### AI Shopping Assistant

- Vietnamese-language fashion advice using a QLoRA adapter.
- Multilingual semantic search with 384-dimensional E5 embeddings.
- Hybrid ranking using cosine similarity and keyword relevance.
- Structured filtering for recognized budget, size, color, and stock constraints.
- Live product retrieval; newly added products and catalog edits become available without retraining the language model.
- Product-vector caching using local SQLite. Changes in prices or stock are read directly from PostgreSQL without rebuilding the vectors.
- Up to four retrieved products passed to the LLM as context.
- Authenticated chat, basic per-user throttling, and single-request inference limits.

<a id="architecture"></a>
## Architecture

```mermaid
flowchart TB
    U["Customer / Staff / Admin"] --> FE["React + TypeScript"]
    FE --> API["FastAPI backend"]
    API <--> DB[("PostgreSQL<br/>Products, users, orders, stock")]
    API --> RET["Hybrid retrieval<br/>Live catalog + filters + keyword ranking"]
    RET --> EMB["Multilingual E5-small<br/>ONNX INT8 · CPU"]
    RET <--> CACHE[("SQLite vector cache")]
    EMB --> RET
    RET --> CTX["Relevant product context"]
    CTX --> LLM["Qwen2.5-1.5B-Instruct<br/>Local QLoRA adapter"]
    LLM --> API
```

1. A customer submits a question through the web interface.
2. FastAPI reads the current active catalog and applies recognized structured constraints.
3. Local E5 embeddings represent the query and eligible product descriptions. Cached vectors are reused when the relevant product content has not changed.
4. Semantic similarity and keyword relevance rank the remaining products.
5. The best matches provide context to the locally fine-tuned Qwen model.
6. The backend returns the generated answer with product references.

The embedding model runs on the CPU so GPU memory remains available for the Qwen model. The stock and price shown in product cards come from the database snapshot obtained during retrieval; generated text still needs to be checked against those facts.

<a id="tech-stack"></a>
## Tech Stack

| Layer | Technology |
| --- | --- |
| Frontend | React 18, TypeScript, Vite, CSS |
| Backend | Python, FastAPI, SQLAlchemy, Alembic |
| Authentication | JWT, Argon2, role-based access control |
| Database | PostgreSQL 16 |
| LLM | Qwen2.5-1.5B-Instruct |
| Fine-tuning | QLoRA, PEFT, Transformers, PyTorch, bitsandbytes |
| Embeddings | Multilingual E5-small, ONNX Runtime, NumPy, Tokenizers |
| Retrieval | Semantic similarity, keyword ranking, structured filters |
| Vector cache | SQLite |
| Deployment | Docker Compose, Caddy |

## Project Structure

```text
AI_Fashion_Shop/
├── backend/
│   ├── app/
│   │   ├── api/               # Authentication, shop, orders and chat
│   │   ├── core/              # Configuration and security
│   │   ├── models/            # SQLAlchemy models
│   │   └── services/          # Catalog, embeddings and hybrid retrieval
│   ├── migrations/            # Alembic database migrations
│   ├── scripts/               # Admin setup, seed data and embedding utilities
│   ├── tests/                 # Retrieval and integration tests
│   ├── requirements.txt
│   └── requirements-embedding.txt
├── frontend/
│   ├── public/                # Brand assets, fonts and demo images
│   └── src/                   # Shop, admin panel, cart and chatbot
├── llm/
│   ├── datasets/              # Vietnamese training, validation and test examples
│   ├── download_model.py
│   ├── train.py
│   ├── train_v2.py
│   ├── evaluate.py
│   ├── evaluate_v2.py
│   ├── inference.py
│   └── serve.py               # Local inference server
├── deployment/               # Docker build and Caddy configuration
├── docker-compose.yml
├── compose.production.yml
├── compose.gpu.yml
├── init_env.py
└── README.md
```

The directories `llm/models/`, `backend/embedding_models/`, `backend/.embedding-cache/` and `uploads/` are generated or populated locally and are not tracked in Git.

<!--
Add real application screenshots in docs/screenshots/ when available.
Example:
## Screenshots
| Storefront | AI assistant |
| --- | --- |
| ![Storefront](docs/screenshots/storefront.png) | ![Assistant](docs/screenshots/chatbot.png) |
![Admin dashboard](docs/screenshots/admin.png)
Do not publish screenshots that expose customer data or credentials.
-->

<a id="getting-started"></a>
## Getting Started — Windows

### 1. Prerequisites

- Python 3.11 (recommended; use an existing compatible Python 3.12 environment if already working).
- Node.js 22 and npm.
- Docker Desktop with Docker Compose.
- Git.
- NVIDIA CUDA-capable GPU for the QLoRA training procedure.

Cấu hình được hướng tới là laptop RTX 4050 6 GB VRAM và RAM 16 GB. Khả năng train và tốc độ suy luận phụ thuộc driver, bộ nhớ trống và độ dài dữ liệu.

```powershell
py -0p
node -v
npm -v
docker compose version
nvidia-smi
```

### 2. Clone and configure

Nếu đã có project trên máy, bỏ qua lệnh clone và mở terminal tại thư mục gốc hiện tại.

```powershell
git clone https://github.com/trog-dev/AI_Fashion_Shop.git
cd AI_Fashion_Shop
```

Tạo `.env` cho lần cài đặt đầu tiên (script không ghi đè file đã tồn tại):

```powershell
py -3.11 init_env.py
docker compose up -d postgres
docker compose ps
```

Giữ nguyên `.env` của lần chạy trước. Chờ PostgreSQL ở trạng thái healthy. Database FashionShop sử dụng port host **5440**, độc lập với UniPortal.

### 3. Backend and database (Terminal 1)

Từ thư mục gốc project:

```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m scripts.create_admin
.\.venv\Scripts\python.exe -m scripts.seed_shop
```

Tạo admin khi được hỏi. Seed là dữ liệu minh họa; chỉ chạy khi cần khởi tạo catalog mẫu. Không reset database nếu đã có sản phẩm hoặc đơn hàng.

### 4. Local embedding model (V5)

Vẫn ở thư mục `backend`:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-embedding.txt
.\.venv\Scripts\python.exe -m scripts.download_embedding
.\.venv\Scripts\python.exe -m scripts.check_embedding --index
```

Lệnh download chỉ tải model ONNX và tokenizer công khai (~135 MB) theo revision cố định, có kiểm tra SHA-256. Sau khi tải xong, embedding hoàn toàn local, không cần token dịch vụ AI.

Lệnh kiểm tra sẽ in thông tin vector 384 chiều và tạo trước cache từ danh mục PostgreSQL. Nếu chưa bật database, có thể kiểm tra model bằng `scripts.check_embedding` không kèm `--index`.

Khởi động backend:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8001
```

### 5. Frontend (Terminal 2)

Mở terminal mới tại thư mục gốc:

```powershell
cd frontend
npm ci
npm run dev
```

| Service | Address |
| --- | --- |
| Storefront | http://localhost:5173 |
| Backend API documentation (development) | http://localhost:8001/docs |
| Backend health | http://localhost:8001/health |
| Local LLM health | http://localhost:8010/health |
| PostgreSQL | localhost:5440 |

Đăng ký tài khoản khách hàng trên website, hoặc dùng tài khoản admin đã tạo. Các chức năng cửa hàng có thể chạy trước khi LLM sẵn sàng; chatbot yêu cầu cả local embedding model và LLM adapter.

<a id="model-training"></a>
## Model Training — Local QLoRA

### Model and configuration

| Setting | V2 training configuration |
| --- | --- |
| Base model | Qwen2.5-1.5B-Instruct |
| Quantization | 4-bit NF4 with double quantization |
| LoRA rank / alpha | 8 / 16 |
| Target modules | `q_proj`, `v_proj` |
| Batch size | 1 |
| Gradient accumulation | 8 |
| Max sequence length | 512 tokens (default) |
| Learning rate | 1e-4 |
| Precision | FP16 |
| Gradient checkpointing | Enabled |
| Default epochs | 1 |

### 1. Prepare the LLM environment

Dùng môi trường ảo riêng trong thư mục `llm`. Không cài PyTorch CUDA vào venv backend.

```powershell
cd llm
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install torch==2.6.0 --index-url https://download.pytorch.org/whl/cu124
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -c "import torch; print(torch.__version__); print(torch.cuda.is_available()); print(torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'No CUDA')"
.\.venv\Scripts\python.exe download_model.py
```

Cần Internet khi cài thư viện và tải trọng số nền lần đầu. Nếu CUDA không được nhận diện, hãy kiểm tra driver NVIDIA và wheel PyTorch. Dừng khi gặp lỗi hết VRAM; kiểm tra độ dài mẫu trước khi giảm max length. Trong lúc train, không chạy inference đồng thời; nên đóng các ứng dụng chiếm nhiều RAM hoặc VRAM.

### 2. Dataset

The bundled V2 dataset contains **1,263 synthetic Vietnamese examples** with catalog context, user questions, and target answers.

| Split | Examples |
| --- | ---: |
| Training | 1,022 |
| Validation | 120 |
| Held-out test | 121 |
| **Total** | **1,263** |

Nguồn dữ liệu là các mẫu tổng hợp theo quy tắc và câu tư vấn viết tay, **không phải dữ liệu khách hàng thật**. Các tập V2 tách biệt danh tính sản phẩm và câu hỏi chuẩn hóa theo manifest. Dữ liệu V1 gồm 88 mẫu train và 16 mẫu validation vẫn được giữ để so sánh.

Các nhóm câu hỏi bao gồm tư vấn phối đồ, ngân sách, giá, size, màu, tồn kho, so sánh sản phẩm, chính sách, và phản hồi an toàn khi thiếu thông tin. Không đưa mật khẩu hoặc thông tin nhận dạng khách hàng vào dataset.

### 3. Fine-tune the V2 adapter

Sau khi tải model nền, có thể bật chế độ offline:

```powershell
$env:HF_HUB_OFFLINE="1"
$env:TRANSFORMERS_OFFLINE="1"
.\.venv\Scripts\python.exe train_v2.py --check-data --max-length 512
```

Kiểm tra báo cáo độ dài mẫu. Nếu tập train và validation phù hợp giới hạn token, có thể chạy smoke test và huấn luyện chính:

```powershell
.\.venv\Scripts\python.exe train_v2.py --max-steps 2 --output models/smoke-v2
.\.venv\Scripts\python.exe train_v2.py --epochs 1
```

Adapter V2 được lưu ở `llm/models/fashion-adapter-v2/`. Nếu thư mục đã tồn tại, script từ chối ghi đè; bỏ qua training hoặc chọn `--output` mới. Khi đã có adapter phù hợp, không cần train lại chỉ để thêm/sửa sản phẩm.

V1 is available for reproducibility:

```powershell
.\.venv\Scripts\python.exe train.py --max-steps 2 --output models/smoke
.\.venv\Scripts\python.exe train.py --epochs 2
.\.venv\Scripts\python.exe evaluate.py
```

Nếu đã có cả adapter V1 và V2, có thể chạy so sánh trên các mẫu test:

```powershell
.\.venv\Scripts\python.exe evaluate_v2.py --limit 24
```

Các script ghi metrics và câu trả lời để đánh giá thủ công. Không công bố độ chính xác giả định; cần đo thực nghiệm trên tập câu hỏi độc lập, so với dữ liệu sản phẩm thật.

### 4. Start the local LLM server (Terminal 3)

Từ thư mục `llm`, chọn adapter đã thực sự huấn luyện:

```powershell
$env:FASHION_ADAPTER="fashion-adapter-v2"
.\.venv\Scripts\python.exe -m uvicorn serve:app --host 127.0.0.1 --port 8010
```

Nếu dùng V1, đặt `FASHION_ADAPTER` là `fashion-adapter`. Backend và LLM dùng cùng `LLM_TOKEN` trong `.env` để xác thực nội bộ. Model được tải từ file local, không tự gọi dịch vụ suy luận bên ngoài.

## Testing and Verification

### Automated tests

Từ thư mục `backend` sau khi cài dependencies:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_retrieval.py -v
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_chat_retrieval_integration.py -v
.\.venv\Scripts\python.exe -m pip install pytest httpx
.\.venv\Scripts\python.exe -m pytest tests -q
```

Retrieval tests use deterministic mock vectors. The integration test uses a separate in-memory SQLite database and mocked inference rather than a live production database.

### Manual checklist

- Tạo hoặc sửa sản phẩm, ảnh và biến thể size/màu/tồn kho; kiểm tra trang cửa hàng.
- Đăng ký khách hàng, thêm vào giỏ, đặt COD, kiểm tra cập nhật tồn kho và hủy đơn phù hợp.
- Kiểm tra quyền customer, staff và admin; ẩn sản phẩm không làm mất lịch sử đơn.
- Kiểm tra chatbot với tên sản phẩm mới và câu hỏi không chứa tên sản phẩm.
- Thử ngân sách, size/màu kết hợp, hết hàng và cập nhật giá.
- Đối chiếu câu trả lời AI với thẻ sản phẩm và dữ liệu thực tế.

| Example question | Expected retrieval behaviour |
| --- | --- |
| Tôi nên mặc gì để đi phỏng vấn? | Rank suitable products by semantic relevance. |
| Có áo trắng size M dưới 400k không? | Match the price and an in-stock variant with both size and color. |
| Shop có sản phẩm mới này không? | Retrieve current catalog data without retraining. |
| Có sản phẩm nào phù hợp ngân sách rất thấp không? | Return no match when explicit constraints cannot be satisfied. |

Trong DevTools → Network → `/api/chat` → Response, kiểm tra `retrieval.mode`. Giá trị `local-hybrid-e5` cho biết pipeline hybrid đang được sử dụng; `local-filter-no-match` cho biết không tìm thấy sản phẩm thỏa bộ lọc cứng. Kiểm tra `products` để đối chiếu tên, giá và biến thể sản phẩm.

## Deployment

The repository includes a Docker Compose and Caddy deployment configuration. **The application is not automatically published by pushing to GitHub.**

Để triển khai lên máy chủ Linux:

1. Chuẩn bị VPS hoặc máy chủ GPU có đủ tài nguyên. CPU inference có thể chậm.
2. Copy source, trọng số nền, adapter QLoRA và model embedding vào đúng đường dẫn. Không copy venv Windows hoặc `node_modules`.
3. Tạo cấu hình `.env` an toàn mới; giữ lại database/media nếu di chuyển dữ liệu. Đặt `DOMAIN` là tên miền sở hữu và cấu hình DNS.
4. Chọn adapter bằng `FASHION_ADAPTER=fashion-adapter-v2` trong `.env` nếu dùng V2.
5. Cài Docker Engine và Compose v2. Khởi động stack:

```bash
python3 init_env.py
# Configure DOMAIN and FASHION_ADAPTER in .env before starting.
docker compose -f docker-compose.yml -f compose.production.yml up -d --build
```

Trên bản cài đặt mới, tạo admin và dữ liệu mẫu nếu cần:

```bash
docker compose -f docker-compose.yml -f compose.production.yml exec backend python -m scripts.create_admin
docker compose -f docker-compose.yml -f compose.production.yml exec backend python -m scripts.seed_shop
```

Caddy cung cấp HTTPS khi DNS và các cổng 80/443 được cấu hình đúng. Chỉ mở cổng công khai cần thiết của reverse proxy; không công khai database PostgreSQL hoặc máy chủ LLM. GPU deployment có file `compose.gpu.yml` bổ sung, yêu cầu NVIDIA Container Toolkit và cấu hình tương thích.

Trước khi sử dụng thương mại, kiểm thử tải, bảo mật, rate limits, cảnh báo/giám sát, sao lưu định kỳ, bảo vệ dữ liệu khách hàng và chất lượng tư vấn. Không dùng các giá trị mẫu trong `.env.example` trên production.

## Limitations and Roadmap

- Only cash-on-delivery (COD) checkout is currently implemented; online payment and real shipping integration are not included.
- The assistant retrieves text-based catalog data, not the visual content of product images.
- The LLM may produce inaccurate text even with correct retrieved facts; evaluate generated responses against the catalog.
- The structured filters recognize common Vietnamese phrasing, not every possible compound or negated request.
- SQLite vector caching and linear similarity ranking are designed for modest catalogs; larger deployments may benefit from pgvector or Qdrant.
- Future work: improved multi-turn consultation and evaluation, payment and shipping integrations, production monitoring, and a scalable vector index.

## Documentation and Model Credits

- [Vietnamese V2 training and UI upgrade guide](HUONG-DAN-NANG-CAP-V2.md)
- [Vietnamese V5 local embedding guide](HUONG-DAN-EMBEDDING-LOCAL-V5.md)
- [Qwen2.5-1.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct) — base language model (Apache-2.0).
- [Multilingual E5-small](https://huggingface.co/intfloat/multilingual-e5-small) — pretrained multilingual embedding model.
- [Xenova ONNX model conversion](https://huggingface.co/Xenova/multilingual-e5-small) — local quantized embedding assets.

<div align="center">
  <strong>Mộc Studio · AI Fashion Shop</strong><br>
  Built as a full-stack AI engineering project with local model inference.
</div>
