FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements file
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

COPY protos/ ./protos/

# ✅ Create proto output dir and generate pb2 files
RUN mkdir -p /app/app/proto && \
    python -m grpc_tools.protoc \
        -I./protos \
        --python_out=./app/proto \
        --grpc_python_out=./app/proto \
        ./protos/guardrail.proto && \
    sed -i 's/^import guardrail_pb2 as guardrail__pb2/from . import guardrail_pb2 as guardrail__pb2/' \
        ./app/proto/guardrail_pb2_grpc.py && \
    touch ./app/proto/__init__.py && \
    echo "✅ Guardrail proto generated"

# Download spacy model
RUN python -m spacy download en_core_web_sm

# Copy application code
COPY . .
COPY otel.py .

# Create necessary directories if needed
RUN mkdir -p /app/logs

# Expose port
EXPOSE 50055


# Run the application
CMD ["python", "-m", "app.grpc_server"]
