FROM python:3.10-slim

WORKDIR /app

RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt && \
    pip install --no-cache-dir grpcio grpcio-tools

COPY app/ ./app/
COPY protos/ ./protos/
COPY otel.py .
# ✅ Generate proto pb2 files into app/proto
RUN mkdir -p ./app/proto && \
    python -m grpc_tools.protoc \
        -I./protos \
        --python_out=./app/proto \
        --grpc_python_out=./app/proto \
        ./protos/anomaly.proto && \
    sed -i 's/^import anomaly_pb2 as anomaly__pb2/from . import anomaly_pb2 as anomaly__pb2/' \
        ./app/proto/anomaly_pb2_grpc.py && \
    touch ./app/proto/__init__.py && \
    echo "✅ Anomaly proto generated"

RUN mkdir -p /app/logs

EXPOSE 50056

CMD ["python", "-m", "app.grpc_server"]