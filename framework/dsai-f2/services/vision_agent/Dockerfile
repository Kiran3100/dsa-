FROM python:3.11-slim

WORKDIR /app

# Install system dependencies — tesseract for OCR
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    build-essential \
    tesseract-ocr \
    tesseract-ocr-eng \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender1 \
    libgl1 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt && \
    pip install --no-cache-dir grpcio grpcio-tools

# Copy app and protos
COPY app/ ./app/
COPY protos/ ./protos/
COPY otel.py .
# ✅ Generate proto pb2 files into app/proto
RUN mkdir -p ./app/proto && \
    python -m grpc_tools.protoc \
        -I./protos \
        --python_out=./app/proto \
        --grpc_python_out=./app/proto \
        ./protos/vision.proto && \
    sed -i 's/^import vision_pb2 as vision__pb2/from . import vision_pb2 as vision__pb2/' \
        ./app/proto/vision_pb2_grpc.py && \
    touch ./app/proto/__init__.py && \
    echo "✅ Vision proto generated"

RUN mkdir -p /app/logs

EXPOSE 50057

CMD ["python", "-m", "app.grpc_server"]