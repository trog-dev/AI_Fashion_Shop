FROM python:3.11-slim
WORKDIR /app
ARG TORCH_INDEX=https://download.pytorch.org/whl/cpu
RUN pip install --no-cache-dir torch==2.6.0 --index-url "$TORCH_INDEX"
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY common.py inference.py serve.py ./
CMD ["uvicorn","serve:app","--host","0.0.0.0","--port","8010"]
