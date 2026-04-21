FROM python:3.10-slim

WORKDIR /app

# Set PYTHONPATH early so it applies to everything
ENV PYTHONPATH="/app:${PYTHONPATH}" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt grpcio grpcio-tools

COPY app/ ./app/
COPY protos/ ./protos/

# ✅ Generate proto pb2 files into app/proto
RUN mkdir -p ./app/grpc_generated && \
    python -m grpc_tools.protoc \
        -I./protos \
        --python_out=./app/grpc_generated \
        --grpc_python_out=./app/grpc_generated \
        ./protos/guardrail.proto && \
    sed -i 's/^import guardrail_pb2 as guardrail__pb2/from . import guardrail_pb2 as guardrail__pb2/' \
        ./app/grpc_generated/guardrail_pb2_grpc.py && \
    touch ./app/grpc_generated/__init__.py && \
    echo "✅  proto generated"


EXPOSE 8001

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001"]