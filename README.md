<div align="center">
  <img src="frontend/public/brand-mark.png" alt="Biểu trưng Mộc Studio" width="88">
  <h1>AI Fashion Shop — Mộc Studio</h1>
  <p><strong>Website thương mại điện tử thời trang tích hợp trợ lý AI được tinh chỉnh và vận hành trên máy chủ riêng.</strong></p>
  <p>Tinh chỉnh QLoRA · RAG kết hợp · Embedding cục bộ · Thương mại điện tử</p>
  <p>
    <a href="#gioi-thieu">Giới thiệu</a> ·
    <a href="#giao-dien">Giao diện</a> ·
    <a href="#chuc-nang">Chức năng</a> ·
    <a href="#kien-truc">Kiến trúc</a> ·
    <a href="#cai-dat">Cài đặt</a> ·
    <a href="#huan-luyen">Huấn luyện AI</a>
  </p>
</div>

![Trang chủ website thời trang Mộc Studio](docs/screenshots/trang-chu.webp)

*Trang chủ Mộc Studio với bộ sưu tập thời trang, thanh tìm kiếm và trợ lý tư vấn.*

<a id="gioi-thieu"></a>
## 1. Giới thiệu dự án

**AI Fashion Shop (Mộc Studio)** là hệ thống thương mại điện tử thời trang được phát triển độc lập từ dự án UniPortal, kết hợp cửa hàng trực tuyến, quản lý sản phẩm, tồn kho, đơn hàng và trợ lý tư vấn thời trang bằng tiếng Việt.

Điểm nổi bật của dự án là tích hợp mô hình ngôn ngữ lớn **Qwen2.5-1.5B-Instruct** được tự tinh chỉnh bằng QLoRA, kết hợp mô hình embedding **Multilingual E5-small** chạy trên CPU và cơ chế truy xuất thông tin kết hợp (Hybrid RAG). Chatbot tham chiếu dữ liệu sản phẩm hiện tại trong PostgreSQL thay vì ghi nhớ giá bán hoặc số lượng tồn kho vào trọng số mô hình.

**Hệ thống không sử dụng API suy luận AI của bên thứ ba** như OpenAI, Gemini, Claude hay Hugging Face Inference. Trọng số mô hình nền công khai được tải một lần; quá trình tinh chỉnh, tạo embedding và suy luận diễn ra trên máy tính hoặc máy chủ do người triển khai quản lý. Backend giao tiếp với mô hình AI qua API HTTP nội bộ của chính dự án.

Đây là dự án tinh chỉnh mô hình đã được huấn luyện trước, không phải huấn luyện mô hình ngôn ngữ từ đầu. Kho mã nguồn chứa mã chương trình và dữ liệu huấn luyện mẫu, không chứa khóa bí mật, dữ liệu khách hàng hoặc các trọng số mô hình được lưu cục bộ. Dự án sử dụng cơ sở dữ liệu riêng, không ghi đè UniPortal.

<a id="giao-dien"></a>
## 2. Giao diện website

Giao diện Mộc Studio theo phong cách tối giản, sử dụng tông xanh rêu và kem, chú trọng hình ảnh sản phẩm và trải nghiệm mua sắm.

### 2.1. Mua sắm theo danh mục

![Giao diện mua sắm theo danh mục quần, váy, áo và áo khoác](docs/screenshots/danh-muc.webp)

Khách hàng có thể duyệt theo nhóm trang phục, tìm kiếm, lọc và sắp xếp sản phẩm.

### 2.2. Danh sách sản phẩm

![Danh sách sản phẩm với hình ảnh, tên, giá và trạng thái còn hàng](docs/screenshots/san-pham.webp)

Thông tin sản phẩm gồm hình ảnh, tên, giá, tình trạng còn hàng và đường dẫn xem chi tiết để lựa chọn biến thể phù hợp.

### 2.3. Trợ lý tư vấn thời trang

![Khu vực bắt đầu tư vấn thời trang và chân trang Mộc Studio](docs/screenshots/tu-van.webp)

Khách hàng có thể mở trợ lý từ nút tư vấn nổi hoặc khu vực bắt đầu tư vấn ở cuối trang để hỏi về trang phục, cách phối đồ, kích cỡ và ngân sách.

<a id="chuc-nang"></a>
## 3. Chức năng hệ thống

### 3.1. Phân quyền người dùng

| Khách hàng | Nhân viên | Quản trị viên |
| --- | --- | --- |
| Xem danh mục và sản phẩm | Quản lý danh mục và sản phẩm | Có toàn bộ chức năng của nhân viên |
| Tìm kiếm, sắp xếp và lọc theo giá | Tải ảnh sản phẩm lên | Tạo và quản lý tài khoản |
| Chọn kích cỡ, màu sắc và số lượng | Quản lý biến thể và tồn kho | Cập nhật vai trò và trạng thái tài khoản |
| Thêm vào giỏ hàng, đặt hàng COD | Xác nhận và cập nhật trạng thái đơn hàng | Xem thống kê đơn hàng và doanh thu |
| Theo dõi, hủy đơn khi đủ điều kiện | Ẩn sản phẩm nhưng giữ lịch sử đơn hàng | Quản lý quyền truy cập |
| Hỏi trợ lý AI về thời trang | Xem đơn hàng của khách | Quản lý danh mục sản phẩm |

Admin có thể tạo tài khoản nhân viên hoặc khách hàng, chỉnh sửa thông tin và khóa tài khoản. Sản phẩm đã có lịch sử đơn hàng được ẩn thay vì xóa cứng; tài khoản có lịch sử giao dịch cũng cần được bảo toàn.

Khi khách đặt hàng COD, backend tính tổng giá dựa trên dữ liệu trong cơ sở dữ liệu và khóa tồn kho trong giao dịch để cập nhật số lượng. Khi hủy đơn đang chờ xử lý theo điều kiện cho phép, tồn kho được hoàn lại. Doanh thu được tính từ các đơn đã giao thành công.

### 3.2. Trợ lý AI tư vấn thời trang

- Tư vấn tiếng Việt bằng bộ trọng số tinh chỉnh QLoRA của mô hình Qwen.
- Tìm kiếm theo ngữ nghĩa bằng vector embedding E5 đa ngôn ngữ gồm 384 chiều.
- Xếp hạng kết hợp độ tương đồng cosine và mức độ khớp từ khóa.
- Áp dụng bộ lọc có cấu trúc khi nhận diện được ngân sách, kích cỡ, màu sắc và tồn kho.
- Truy xuất trực tiếp danh mục sản phẩm hiện tại: sản phẩm mới và nội dung được cập nhật có thể được sử dụng để tư vấn mà không cần huấn luyện lại LLM.
- Lưu tạm vector sản phẩm trong SQLite; giá và tồn kho được đọc từ PostgreSQL mà không cần tạo lại vector nếu nội dung cần embedding không đổi.
- Truyền tối đa bốn sản phẩm phù hợp vào ngữ cảnh của mô hình ngôn ngữ.
- Yêu cầu đăng nhập khi trò chuyện, giới hạn tần suất theo tài khoản và giới hạn một yêu cầu suy luận đồng thời.
- Chỉ sử dụng danh mục sản phẩm công khai, không truy xuất thông tin cá nhân trong đơn hàng.

<a id="kien-truc"></a>
## 4. Kiến trúc hệ thống

```mermaid
flowchart TB
    U["Khách hàng / Nhân viên / Quản trị viên"] --> FE["Giao diện React + TypeScript"]
    FE --> API["Máy chủ FastAPI"]
    API <--> DB[("PostgreSQL<br/>Sản phẩm, tài khoản, đơn hàng, tồn kho")]
    API --> RET["Truy xuất kết hợp<br/>Danh mục hiện tại, bộ lọc và từ khóa"]
    RET --> EMB["Multilingual E5-small<br/>ONNX INT8 trên CPU"]
    RET <--> CACHE[("Bộ nhớ đệm vector SQLite")]
    EMB --> RET
    RET --> CTX["Ngữ cảnh sản phẩm phù hợp"]
    CTX --> LLM["Qwen2.5-1.5B-Instruct<br/>Bộ trọng số tinh chỉnh QLoRA cục bộ"]
    LLM --> API
```

### Quy trình xử lý câu hỏi

1. Khách hàng gửi câu hỏi thông qua giao diện website.
2. FastAPI đọc danh mục sản phẩm đang hoạt động và áp dụng các điều kiện lọc đã nhận diện.
3. Mô hình E5 chạy cục bộ chuyển câu hỏi và mô tả sản phẩm phù hợp thành vector; hệ thống sử dụng lại vector đã lưu nếu nội dung không đổi.
4. Các sản phẩm được xếp hạng bằng độ tương đồng ngữ nghĩa và từ khóa.
5. Những sản phẩm phù hợp nhất được đưa vào ngữ cảnh để mô hình Qwen đã tinh chỉnh tạo câu trả lời.
6. Backend trả về nội dung tư vấn và danh sách sản phẩm tham chiếu cho giao diện người dùng.

Embedding chạy trên CPU để dành bộ nhớ GPU cho Qwen. Giá và tồn kho trên thẻ sản phẩm được lấy từ dữ liệu tại thời điểm truy xuất; câu trả lời do LLM tạo vẫn cần được đối chiếu với thông tin thực tế.

<a id="cong-nghe"></a>
## 5. Công nghệ sử dụng

| Thành phần | Công nghệ |
| --- | --- |
| Giao diện người dùng | React 18, TypeScript, Vite, CSS |
| Máy chủ ứng dụng | Python, FastAPI, SQLAlchemy, Alembic |
| Xác thực và phân quyền | JWT, Argon2, phân quyền theo vai trò |
| Cơ sở dữ liệu | PostgreSQL 16 |
| Mô hình ngôn ngữ lớn | Qwen2.5-1.5B-Instruct |
| Tinh chỉnh mô hình | QLoRA, PEFT, Transformers, PyTorch, bitsandbytes |
| Mô hình embedding | Multilingual E5-small, ONNX Runtime, NumPy, Tokenizers |
| Truy xuất dữ liệu | Tìm kiếm ngữ nghĩa, xếp hạng từ khóa, bộ lọc có cấu trúc |
| Bộ nhớ đệm vector | SQLite |
| Triển khai | Docker Compose, Caddy |

## 6. Cấu trúc thư mục

```text
AI_Fashion_Shop/
├── backend/
│   ├── app/
│   │   ├── api/               # Xác thực, cửa hàng, đơn hàng và trò chuyện
│   │   ├── core/              # Cấu hình và bảo mật
│   │   ├── models/            # Mô hình dữ liệu SQLAlchemy
│   │   └── services/          # Danh mục, embedding và truy xuất kết hợp
│   ├── migrations/            # Di chuyển lược đồ cơ sở dữ liệu Alembic
│   ├── scripts/               # Tạo quản trị viên, dữ liệu mẫu và công cụ embedding
│   ├── tests/                 # Kiểm thử truy xuất và tích hợp
│   ├── requirements.txt
│   └── requirements-embedding.txt
├── frontend/
│   ├── public/                # Biểu trưng, phông chữ và ảnh minh họa
│   └── src/                   # Cửa hàng, trang quản trị, giỏ hàng và chatbot
├── llm/
│   ├── datasets/              # Dữ liệu huấn luyện, xác thực và kiểm thử tiếng Việt
│   ├── download_model.py
│   ├── train.py
│   ├── train_v2.py
│   ├── evaluate.py
│   ├── evaluate_v2.py
│   ├── inference.py
│   └── serve.py               # Máy chủ suy luận cục bộ
├── deployment/               # Cấu hình Docker và Caddy
├── docs/
│   └── screenshots/          # Ảnh chụp giao diện website
├── docker-compose.yml
├── compose.production.yml
├── compose.gpu.yml
├── init_env.py
└── README.md
```

Các thư mục `llm/models/`, `backend/embedding_models/`, `backend/.embedding-cache/` và `uploads/` được tạo hoặc chứa dữ liệu cục bộ, không đưa lên Git. Không công khai file `.env`, thông tin đăng nhập hoặc dữ liệu của khách hàng.

<a id="cai-dat"></a>
## 7. Cài đặt và chạy website trên Windows

### Bước 1. Chuẩn bị môi trường

- Python 3.11 (khuyến nghị; nếu môi trường Python 3.12 tương thích đã chạy ổn định thì có thể tiếp tục sử dụng).
- Node.js 22 và npm.
- Docker Desktop có Docker Compose.
- Git.
- GPU NVIDIA hỗ trợ CUDA để huấn luyện QLoRA theo hướng dẫn bên dưới.

Cấu hình được hướng tới là laptop RTX 4050 6 GB VRAM và RAM 16 GB. Khả năng huấn luyện và tốc độ suy luận phụ thuộc vào trình điều khiển, bộ nhớ trống và độ dài dữ liệu.

Mở PowerShell để kiểm tra phiên bản đã cài đặt:

```powershell
py -0p
node -v
npm -v
docker compose version
nvidia-smi
```

### Bước 2. Tải mã nguồn và cấu hình

Nếu đã có dự án trên máy, bỏ qua lệnh tải mã nguồn và mở terminal tại thư mục gốc hiện tại.

```powershell
git clone https://github.com/trog-dev/AI_Fashion_Shop.git
cd AI_Fashion_Shop
```

Bật Docker Desktop. Tạo file `.env` cho lần cài đặt đầu tiên (script không ghi đè file đã tồn tại):

```powershell
py -3.11 init_env.py
docker compose up -d postgres
docker compose ps
```

Giữ nguyên file `.env` ở những lần chạy sau. Chờ PostgreSQL ở trạng thái hoạt động tốt (`healthy`). Cơ sở dữ liệu FashionShop sử dụng cổng máy chủ **5440**, độc lập với UniPortal.

### Bước 3. Cài đặt backend và cơ sở dữ liệu (Terminal 1)

Từ thư mục gốc dự án:

```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m scripts.create_admin
.\.venv\Scripts\python.exe -m scripts.seed_shop
```

Tạo tài khoản quản trị viên khi được yêu cầu. Dữ liệu khởi tạo là dữ liệu minh họa; chỉ chạy `scripts.seed_shop` khi cần tạo danh mục mẫu. Không đặt lại cơ sở dữ liệu nếu đã có sản phẩm hoặc đơn hàng.

### Bước 4. Cài đặt mô hình embedding cục bộ (V5)

Tiếp tục trong thư mục `backend`:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-embedding.txt
.\.venv\Scripts\python.exe -m scripts.download_embedding
.\.venv\Scripts\python.exe -m scripts.check_embedding --index
```

Lệnh tải mô hình chỉ tải trọng số ONNX và bộ tách từ công khai (~135 MB) theo phiên bản cố định, có kiểm tra SHA-256. Sau khi tải xong, quá trình embedding chạy hoàn toàn cục bộ và không cần khóa API AI.

Lệnh kiểm tra in thông tin vector 384 chiều và tạo trước bộ nhớ đệm từ danh mục PostgreSQL. Nếu chưa bật cơ sở dữ liệu, có thể chạy `scripts.check_embedding` không kèm `--index` để kiểm tra mô hình.

Khởi động backend:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8001
```

Nếu cổng 8001 đang được UniPortal sử dụng, tắt tiến trình backend UniPortal trước; không cần xóa cơ sở dữ liệu.

### Bước 5. Khởi động giao diện website (Terminal 2)

Mở terminal mới từ thư mục gốc dự án:

```powershell
cd frontend
npm ci
npm run dev
```

### Địa chỉ truy cập

| Dịch vụ | Địa chỉ |
| --- | --- |
| Cửa hàng trực tuyến | http://localhost:5173 |
| Tài liệu API backend (môi trường phát triển) | http://localhost:8001/docs |
| Kiểm tra trạng thái backend | http://localhost:8001/health |
| Kiểm tra trạng thái LLM cục bộ | http://localhost:8010/health |
| PostgreSQL | localhost:5440 |

Đăng ký tài khoản khách hàng qua website, hoặc sử dụng tài khoản quản trị viên vừa tạo. Các chức năng cửa hàng có thể chạy trước khi AI sẵn sàng; để chatbot hoạt động cần có mô hình embedding và bộ trọng số tinh chỉnh LLM, đồng thời khởi động máy chủ LLM theo phần tiếp theo. Giữ các terminal cung cấp dịch vụ đang hoạt động.

<a id="huan-luyen"></a>
## 8. Huấn luyện và vận hành LLM cục bộ bằng QLoRA

### 8.1. Cấu hình huấn luyện phiên bản V2

| Thông số | Giá trị |
| --- | --- |
| Mô hình nền | Qwen2.5-1.5B-Instruct |
| Lượng tử hóa | NF4 4-bit, lượng tử hóa kép |
| Hạng LoRA / hệ số alpha | 8 / 16 |
| Mô-đun đích | `q_proj`, `v_proj` |
| Kích thước lô | 1 |
| Số bước tích lũy gradient | 8 |
| Độ dài chuỗi tối đa | 512 token (mặc định) |
| Tốc độ học | 1e-4 |
| Độ chính xác tính toán | FP16 |
| Kỹ thuật lưu điểm kiểm tra gradient | Bật |
| Số vòng huấn luyện mặc định | 1 |

### Bước 1. Chuẩn bị môi trường LLM

Sử dụng môi trường ảo riêng trong thư mục `llm`. Không cài PyTorch CUDA vào môi trường ảo của backend.

Mở terminal mới từ thư mục gốc:

```powershell
cd llm
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install torch==2.6.0 --index-url https://download.pytorch.org/whl/cu124
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -c "import torch; print(torch.__version__); print(torch.cuda.is_available()); print(torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'No CUDA')"
.\.venv\Scripts\python.exe download_model.py
```

Cần Internet khi cài thư viện và tải trọng số nền lần đầu. Nếu CUDA không được nhận diện, hãy kiểm tra trình điều khiển NVIDIA và bản PyTorch đã cài. Dừng khi gặp lỗi hết VRAM; kiểm tra độ dài mẫu trước khi giảm độ dài chuỗi tối đa. Giảm số mẫu dữ liệu không tự làm giảm VRAM mỗi bước huấn luyện. Trong lúc huấn luyện, không chạy suy luận đồng thời; nên đóng ứng dụng chiếm nhiều RAM hoặc VRAM.

### Bước 2. Dữ liệu huấn luyện

Bộ dữ liệu V2 đi kèm gồm **1.263 mẫu tiếng Việt tổng hợp**, có ngữ cảnh danh mục sản phẩm, câu hỏi người dùng và câu trả lời mục tiêu.

| Tập dữ liệu | Số mẫu |
| --- | ---: |
| Huấn luyện | 1.022 |
| Xác thực | 120 |
| Kiểm thử độc lập | 121 |
| **Tổng cộng** | **1.263** |

Nguồn dữ liệu là các mẫu tổng hợp theo quy tắc và câu tư vấn viết tay, **không phải dữ liệu khách hàng thật**. Các tập V2 tách biệt danh tính sản phẩm và câu hỏi chuẩn hóa theo tệp mô tả dữ liệu. Dữ liệu V1 gồm 88 mẫu huấn luyện và 16 mẫu xác thực vẫn được giữ để so sánh.

Các nhóm câu hỏi gồm tư vấn phối đồ, ngân sách, giá, kích cỡ, màu sắc, tồn kho, so sánh sản phẩm, chính sách và phản hồi khi thiếu thông tin. Không đưa mật khẩu, số điện thoại hoặc thông tin nhận dạng khách hàng vào tập huấn luyện.

### Bước 3. Tinh chỉnh mô hình phiên bản V2

Sau khi tải xong mô hình nền, bật chế độ ngoại tuyến:

```powershell
$env:HF_HUB_OFFLINE="1"
$env:TRANSFORMERS_OFFLINE="1"
.\.venv\Scripts\python.exe train_v2.py --check-data --max-length 512
```

Kiểm tra báo cáo độ dài mẫu. Nếu tập huấn luyện và xác thực phù hợp với giới hạn token, chạy thử hai bước để kiểm tra môi trường CUDA/VRAM rồi thực hiện huấn luyện chính:

```powershell
.\.venv\Scripts\python.exe train_v2.py --max-steps 2 --output models/smoke-v2
.\.venv\Scripts\python.exe train_v2.py --epochs 1
```

Bộ trọng số tinh chỉnh V2 được lưu tại `llm/models/fashion-adapter-v2/`. Nếu thư mục đã tồn tại, script từ chối ghi đè; bỏ qua huấn luyện hoặc sử dụng đường dẫn `--output` mới. Khi đã có bộ trọng số phù hợp, không cần huấn luyện lại chỉ để thêm hoặc sửa sản phẩm.

Có thể sử dụng phiên bản V1 để tái lập kết quả cũ:

```powershell
.\.venv\Scripts\python.exe train.py --max-steps 2 --output models/smoke
.\.venv\Scripts\python.exe train.py --epochs 2
.\.venv\Scripts\python.exe evaluate.py
```

Nếu đã có cả hai bộ trọng số V1 và V2, chạy so sánh trên các mẫu kiểm thử:

```powershell
.\.venv\Scripts\python.exe evaluate_v2.py --limit 24
```

Các script lưu chỉ số đánh giá và câu trả lời để đối chiếu thủ công. Phiên bản V1 lưu giá trị hàm mất mát đánh giá trong `training_metrics.json` và câu trả lời so sánh trong `evaluation.jsonl`. Không công bố độ chính xác khi chưa đo thực nghiệm; cần kiểm tra trên câu hỏi độc lập và dữ liệu sản phẩm thật.

### Bước 4. Khởi động máy chủ LLM cục bộ (Terminal 3)

Từ thư mục `llm`, chọn bộ trọng số đã thực sự được huấn luyện và khởi động:

```powershell
$env:FASHION_ADAPTER="fashion-adapter-v2"
.\.venv\Scripts\python.exe -m uvicorn serve:app --host 127.0.0.1 --port 8010
```

Nếu dùng V1, đặt `FASHION_ADAPTER` là `fashion-adapter`. Backend và LLM dùng cùng khóa `LLM_TOKEN` trong file `.env` để xác thực nội bộ. Mô hình được tải từ file cục bộ và không tự gọi dịch vụ suy luận bên ngoài.

Khi cả backend, giao diện và máy chủ LLM đã hoạt động, đăng nhập website và mở **Tư vấn thời trang**.

## 9. Kiểm thử và đánh giá

### 9.1. Kiểm thử tự động

Từ thư mục `backend` sau khi cài các thư viện:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_retrieval.py -v
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_chat_retrieval_integration.py -v
.\.venv\Scripts\python.exe -m pip install pytest httpx
.\.venv\Scripts\python.exe -m pytest tests -q
```

Kiểm thử truy xuất sử dụng vector giả lập có kết quả cố định. Kiểm thử tích hợp sử dụng cơ sở dữ liệu SQLite riêng trong bộ nhớ và suy luận giả lập, không sử dụng cơ sở dữ liệu đang vận hành thực tế.

### 9.2. Kiểm thử thủ công trên website

- [ ] Tạo hoặc sửa sản phẩm, tải ảnh và cập nhật biến thể kích cỡ, màu sắc, tồn kho.
- [ ] Đăng ký khách hàng, thêm vào giỏ hàng, đặt COD và kiểm tra tồn kho khi đặt hoặc hủy đơn.
- [ ] Kiểm tra quyền khách hàng, nhân viên và quản trị viên; ẩn sản phẩm không làm mất lịch sử đơn.
- [ ] Thêm sản phẩm mới và hỏi chatbot bằng tên sản phẩm hoặc mô tả không chứa tên sản phẩm.
- [ ] Kiểm tra điều kiện ngân sách, màu sắc, kích cỡ, hết hàng và thay đổi giá.
- [ ] Đối chiếu câu trả lời AI với thẻ sản phẩm và dữ liệu thực tế.

### 9.3. Ví dụ kiểm thử chatbot

| Câu hỏi mẫu | Kết quả truy xuất mong đợi |
| --- | --- |
| Tôi nên mặc gì để đi phỏng vấn? | Xếp hạng các sản phẩm phù hợp dựa trên độ tương đồng ngữ nghĩa. |
| Có áo trắng size M dưới 400k không? | Lọc đúng mức giá và biến thể còn hàng có cả màu trắng lẫn kích cỡ M. |
| Shop có sản phẩm mới này không? | Truy xuất dữ liệu danh mục hiện tại mà không cần huấn luyện lại LLM. |
| Có sản phẩm nào dưới 50.000 đồng không? | Không trả về sản phẩm nếu không có mặt hàng nào thỏa mãn điều kiện giá. |

Để xác nhận embedding đang tham gia vào quy trình, mở công cụ dành cho nhà phát triển (DevTools) → Network → yêu cầu `/api/chat` → Response và kiểm tra `retrieval.mode`:

- `local-hybrid-e5`: đang sử dụng quy trình truy xuất kết hợp với embedding E5 cục bộ.
- `local-filter-no-match`: không tìm thấy sản phẩm thỏa mãn bộ lọc bắt buộc.

Kiểm tra trường `products` để đối chiếu tên, giá và biến thể sản phẩm. Đây là cách xác minh dữ liệu truy xuất, không phải bằng chứng rằng mọi câu trả lời do LLM tạo đều chính xác.

## 10. Triển khai website công khai

Dự án có sẵn cấu hình Docker Compose và Caddy để triển khai. **Đẩy mã nguồn lên GitHub không đồng nghĩa với việc website đã được công khai trên Internet.**

Để triển khai trên máy chủ Linux:

1. Chuẩn bị VPS hoặc máy chủ GPU có đủ tài nguyên. Suy luận bằng CPU có thể chậm.
2. Sao chép mã nguồn, trọng số nền, bộ trọng số tinh chỉnh QLoRA và mô hình embedding vào đúng đường dẫn. Không sao chép môi trường ảo Windows hoặc `node_modules`.
3. Tạo file `.env` mới và an toàn trên máy chủ; sao lưu và chuyển cơ sở dữ liệu, ảnh tải lên nếu cần giữ dữ liệu. Đặt `DOMAIN` là tên miền của bạn và cấu hình bản ghi DNS A/AAAA tương ứng.
4. Đặt `FASHION_ADAPTER=fashion-adapter-v2` trong `.env` nếu sử dụng V2.
5. Cài Docker Engine và Docker Compose v2, sau đó khởi động:

```bash
python3 init_env.py
# Chỉnh DOMAIN và FASHION_ADAPTER trong .env trước khi khởi động.
docker compose -f docker-compose.yml -f compose.production.yml up -d --build
```

Trên môi trường mới, tạo quản trị viên và dữ liệu mẫu nếu cần:

```bash
docker compose -f docker-compose.yml -f compose.production.yml exec backend python -m scripts.create_admin
docker compose -f docker-compose.yml -f compose.production.yml exec backend python -m scripts.seed_shop
```

Caddy cung cấp HTTPS khi tên miền, DNS và cổng 80/443 được cấu hình đúng. Chỉ mở các cổng công khai cần thiết của máy chủ trung gian; không công khai cơ sở dữ liệu PostgreSQL, tài liệu Swagger hoặc máy chủ LLM.

Mặc định dùng CPU. Để triển khai trên máy chủ GPU có NVIDIA Container Toolkit và Docker Compose hỗ trợ GPU, thêm `-f compose.gpu.yml` vào các lệnh Docker Compose phía trên.

Trước khi sử dụng thương mại, cần kiểm thử tải và bảo mật, giới hạn tần suất đăng nhập/đăng ký, giám sát và cảnh báo, sao lưu định kỳ, bảo vệ dữ liệu khách hàng, chính sách giao hàng/đổi trả và kiểm tra chất lượng tư vấn AI. Không sử dụng nguyên các giá trị mẫu trong `.env.example` trên môi trường thực tế.

## 11. Hạn chế và hướng phát triển

### Hạn chế hiện tại

- Chỉ hỗ trợ thanh toán khi nhận hàng (COD), chưa tích hợp thanh toán trực tuyến hoặc dịch vụ vận chuyển thực tế.
- Chưa có mã giảm giá, quy trình khôi phục mật khẩu, email hoặc hệ thống chính sách cửa hàng hoàn chỉnh.
- Trợ lý truy xuất dữ liệu văn bản trong danh mục, chưa phân tích trực tiếp nội dung hình ảnh sản phẩm.
- LLM có thể tạo câu trả lời không chính xác kể cả khi dữ liệu truy xuất đúng; cần đối chiếu kết quả thực tế.
- Bộ lọc nhận diện các cách diễn đạt tiếng Việt phổ biến, chưa xử lý được mọi câu hỏi phức hợp hoặc phủ định.
- Bộ nhớ đệm SQLite và xếp hạng độ tương đồng tuyến tính phù hợp với danh mục quy mô vừa và nhỏ.

### Hướng phát triển

- [ ] Mở rộng và nâng cao chất lượng dữ liệu tinh chỉnh tiếng Việt.
- [ ] Cải thiện tư vấn nhiều lượt và đánh giá chất lượng câu trả lời tự động.
- [ ] Tích hợp thanh toán trực tuyến và dịch vụ vận chuyển.
- [ ] Tăng cường giám sát, bảo mật và kiểm thử khi triển khai công khai.
- [ ] Nghiên cứu chỉ mục vector có khả năng mở rộng như pgvector hoặc Qdrant cho danh mục lớn.

## 12. Tài liệu và nguồn mô hình

- [Hướng dẫn nâng cấp giao diện và huấn luyện V2](HUONG-DAN-NANG-CAP-V2.md)
- [Hướng dẫn tích hợp embedding cục bộ V5](HUONG-DAN-EMBEDDING-LOCAL-V5.md)
- [Qwen2.5-1.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct) — mô hình ngôn ngữ nền, giấy phép Apache-2.0.
- [Multilingual E5-small](https://huggingface.co/intfloat/multilingual-e5-small) — mô hình embedding đa ngôn ngữ đã được huấn luyện trước.
- [Bản chuyển đổi ONNX của Xenova](https://huggingface.co/Xenova/multilingual-e5-small) — trọng số embedding lượng tử hóa để chạy cục bộ.
- [Tài liệu tinh chỉnh mô hình lượng tử hóa với Transformers](https://huggingface.co/docs/transformers/quantization/finetune).

---

<div align="center">
  <strong>Mộc Studio · AI Fashion Shop</strong>
  <p>Dự án thương mại điện tử tích hợp trí tuệ nhân tạo với mô hình chạy trên máy chủ riêng.</p>
</div>
