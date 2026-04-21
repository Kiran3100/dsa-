FROM python:3.10-slim

WORKDIR /app

# Install build dependencies for grpc
RUN apt-get update && \
    apt-get install -y --no-install-recommends gcc g++ && \
    rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy protos first
COPY protos/ ./protos/

# Create proto directory
RUN mkdir -p app/proto

# Generate gRPC files
RUN python -m grpc_tools.protoc \
    -I./protos \
    --python_out=./app/proto \
    --grpc_python_out=./app/proto \
    ./protos/sentiment.proto

# Fix imports in generated gRPC files
RUN sed -i 's/^import sentiment_pb2 as sentiment__pb2/from . import sentiment_pb2 as sentiment__pb2/' app/proto/sentiment_pb2_grpc.py

# Copy application code
COPY app/ ./app/
COPY otel.py .

# Create __init__.py files
RUN touch app/__init__.py && \
    echo "from . import sentiment_pb2" > app/proto/__init__.py && \
    echo "from . import sentiment_pb2_grpc" >> app/proto/__init__.py && \
    echo "" >> app/proto/__init__.py && \
    echo "__all__ = ['sentiment_pb2', 'sentiment_pb2_grpc']" >> app/proto/__init__.py

EXPOSE 50052

CMD ["python", "-m", "app.grpc_server"]