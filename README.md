# Mộc Studio / FashionShop

Project độc lập chuyển đổi từ UniPortal: dùng lại JWT/Argon2, FastAPI, SQLAlchemy, Alembic, React + TypeScript, Vite proxy và mô hình Docker Compose. Frontend/DB học thuật được thay thế bằng cửa hàng thời trang. Không ghi đè UniPortal và không dùng lại DB cũ. PostgreSQL port 5440.
**Không gọi Gemini, OpenAI, Claude hay Hugging Face inference.** Qwen2.5-1.5B-Instruct (Apache-2.0) là trọng số nền tải một lần; tự fine-tuning adapter QLoRA trên máy của bạn, rồi suy luận bằng Transformers/PEFT tại máy chủ do bạn quản lý. HTTP giữa backend và LLM là API nội bộ của chính project, không phải API AI bên thứ ba.

## 1. Cài và chạy website (Windows PowerShell)

Yêu cầu Python 3.11, Node.js 22, Docker Desktop đang chạy.
Giải nén, mở thư mục FashionShop bằng VS Code. **Không copy đè vào UniPortal.**
Kiểm tra:
```powershell
py -0p
node -v
npm -v
docker compose version
nvidia-smi
```
Tạo .env tự động với mật khẩu DB và khóa ngẫu nhiên (giữ nguyên ở lần chạy sau):
```powershell
py -3.11 init_env.py
docker compose up -d postgres
docker compose ps
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m scripts.create_admin
.\.venv\Scripts\python.exe -m scripts.seed_shop
.\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8001 --reload
```
Nếu port 8001 đang bị UniPortal sử dụng, tắt terminal UniPortal trước (không xóa DB). Chờ PostgreSQL healthy rồi chạy migration. Script seed chỉ chạy khi DB chưa có sản phẩm, dữ liệu minh họa có thể chỉnh và upload ảnh thật trong quản trị.
Terminal 2 (mở từ gốc FashionShop):
```powershell
cd frontend
npm ci
npm run dev
```
Mở http://localhost:5173 . Backend docs: http://localhost:8001/docs .
Đăng ký khách hàng qua web, đăng nhập admin vừa tạo để quản trị. Có thể chạy toàn bộ chức năng cửa hàng trước khi train mô hình: chatbot lúc này trả lỗi rõ ràng, không giả lập AI.

## 2. Huấn luyện LLM trực tiếp trên RTX 4050 6 GB

Ưu tiên Qwen2.5-1.5B-Instruct, QLoRA NF4 4-bit, rank 8, batch 1, gradient accumulation 8, max length 384 và gradient checkpointing. Đây là cấu hình thử nghiệm tiết kiệm VRAM, không đảm bảo vừa mọi máy/driver. Đóng ứng dụng chiếm RAM, Docker/backend/frontend khi huấn luyện lần đầu; cắm sạc. Dừng khi bị OOM; thử --max-length 256 sau khi rút ngắn các dòng dữ liệu dài, hoặc dùng ít dữ liệu hơn để kiểm thử (ít dữ liệu không tự giảm VRAM mỗi bước).
Trên terminal mới từ gốc:
```powershell
cd llm
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install torch==2.6.0 --index-url https://download.pytorch.org/whl/cu124
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -c "import torch; print(torch.__version__); print(torch.cuda.is_available()); print(torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'No CUDA')"
.\.venv\Scripts\python.exe download_model.py
```
Lần đầu cần mạng để tải trọng số (vài GB) và thư viện; không sử dụng dịch vụ inference bên ngoài. Nếu CUDA False, kiểm tra driver NVIDIA và wheel CUDA trước khi train.
Dữ liệu đã có: datasets/train.jsonl (88 dòng minh họa) và datasets/validation.jsonl (16 dòng tách tên sản phẩm). Là dữ liệu tổng hợp nhỏ, chưa phải bộ dữ liệu thương mại. Sửa hoặc bổ sung câu hỏi, dữ liệu sản phẩm, trả lời tiếng Việt do bạn tự xác nhận. Không đưa dữ liệu khách hàng, số điện thoại, mật khẩu vào train. Validation hiện dùng mẫu câu tương tự nhưng sản phẩm khác, cần bộ kiểm thử độc lập đa dạng trước khi công bố chất lượng.
```powershell
$env:HF_HUB_OFFLINE="1"
$env:TRANSFORMERS_OFFLINE="1"
.\.venv\Scripts\python.exe train.py --max-steps 2 --output models/smoke
.\.venv\Scripts\python.exe train.py --epochs 2
.\.venv\Scripts\python.exe evaluate.py
```
Smoke train chỉ để kiểm tra CUDA/VRAM; model chính lưu adapter trong models/fashion-adapter. File training_metrics.json lưu eval loss; evaluation.jsonl chứa câu trả lời base/adapter để đánh giá thủ công đúng giá, size, tồn kho, không bịa và phong cách. Chưa có score thực nghiệm trước khi tự chạy. Không hứa chất lượng chỉ từ 88 mẫu. Dữ liệu mới cần curated và nhiều hơn; train lại adapter để cải thiện phong cách, RAG lấy giá/tồn kho hiện tại từ DB chứ không đóng băng giá vào weights.
Chạy inference:
```powershell
.\.venv\Scripts\python.exe -m uvicorn serve:app --host 127.0.0.1 --port 8010
```
Server yêu cầu adapter thật, dùng khóa LLM_TOKEN nội bộ, không tự tải model nếu thiếu. Web /api/chat gọi nội bộ. Trong lúc train không chạy inference đồng thời. Tại web đăng nhập rồi mở Tư vấn thời trang. Chatbot chỉ đọc danh mục sản phẩm công khai, không đọc PII đơn hàng. Sản phẩm gợi ý được tìm theo từ khóa tiếng Việt chuẩn hóa và tài liệu DB hiện thời (retrieval + generation); không dùng Qdrant trong bản đầu tiên để nhẹ RAM, chưa hỗ trợ semantic embeddings. LLM có thể trả lời sai, nên kiểm thử và không cam kết chính sách chưa cấu hình.
Nguồn model: https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct ; QLoRA docs: https://huggingface.co/docs/transformers/quantization/finetune .

## 3. Kiểm tra chức năng
- Admin đăng nhập, tạo nhân viên hoặc khách hàng, sửa tên/quyền/khóa tài khoản (không xóa tài khoản có lịch sử).
- Tạo danh mục / sản phẩm / ảnh JPG PNG / biến thể màu và size, tồn kho. Ẩn sản phẩm thay xóa cứng để giữ lịch sử đơn.
- Khách đăng ký và mua hàng COD: backend tự tính giá từ DB, khóa tồn kho trong transaction, hủy đơn pending hoàn tồn. Admin/nhân viên xác nhận → giao → đã giao. Doanh thu là tổng đơn đã giao.
- Chatbot yêu cầu đăng nhập, giới hạn đồng thời 1 câu hỏi, có khoảng nghỉ ngắn theo tài khoản.
- Hệ thống chưa tích hợp thanh toán online, vận chuyển thật, mã giảm giá, chính sách cửa hàng, phục hồi mật khẩu hay email. Chưa có ảnh sản phẩm thật, hãy dùng chức năng upload.
- Test (sau khi cài deps backend): `.\.venv\Scripts\python.exe -m pip install pytest httpx` rồi `.\.venv\Scripts\python.exe -m pytest tests -q`.

## 4. Public website (chưa triển khai thật)

Sau khi local test và train xong, thuê VPS Linux có dung lượng RAM/CPU phù hợp (1.5B chạy CPU có thể chậm), hoặc máy chủ GPU. Copy source và **cả trọng số nền + adapter** từ llm/models; không copy .venv Windows, node_modules, mật khẩu cũ. Sao lưu DB và media nếu cần chuyển dữ liệu.
Tạo .env mới bằng python3 init_env.py trên server. Chỉnh DOMAIN thành domain bạn sở hữu (VD shop.tenmiencuaban.vn); trỏ DNS A/AAAA tới server; mở TCP 80/443, chỉ giữ SSH quản trị; không mở port 5440, 8001, 8010 ra Internet. Dùng mật khẩu hex do script sinh, không ký tự đặc biệt URL.
Trên Linux cài Docker Engine và Compose v2, chạy:
```bash
docker compose -f docker-compose.yml -f compose.production.yml up -d --build
docker compose -f docker-compose.yml -f compose.production.yml exec backend python -m scripts.create_admin
docker compose -f docker-compose.yml -f compose.production.yml exec backend python -m scripts.seed_shop
```
Caddy tự cung cấp HTTPS khi DNS/domain hợp lệ và port mở. Mô hình CPU default; GPU host có NVIDIA Container Toolkit và Compose hỗ trợ gpus: all thì thêm `-f compose.gpu.yml` vào tất cả lệnh (build CUDA wheel).
Chưa phải triển khai thương mại hoàn chỉnh: cần kiểm thử tải, các luồng bảo mật, rate limit login/registration phía reverse proxy, giám sát, sao lưu định kỳ, quy định giao hàng/đổi trả, bảo vệ thông tin khách, chống lạm dụng, và kiểm tra chất lượng LLM trước khi public. Không public swagger, database, model server. Không dùng `.env.example` nguyên bản trên production.
