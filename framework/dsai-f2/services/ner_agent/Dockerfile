FROM python:3.10-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY protos/ ./protos/

RUN mkdir -p ./app/proto && \
      python -m grpc_tools.protoc \
    -I./protos \
    --python_out=./app/proto \
    --grpc_python_out=./app/proto \
    ./protos/ner.proto && \
    sed -i 's/^import ner_pb2 as ner__pb2/from . import ner_pb2 as ner__pb2/' ./app/proto/ner_pb2_grpc.py && \
    touch ./app/proto/__init__.py

COPY app ./app
COPY otel.py .
EXPOSE 50054


# Create __init__.py files
RUN touch app/__init__.py && \
    echo "from . import ner_pb2" > app/proto/__init__.py && \
    echo "from . import ner_pb2_grpc" >> app/proto/__init__.py && \
    echo "" >> app/proto/__init__.py && \
    echo "__all__ = ['ner_pb2', 'ner_pb2_grpc']" >> app/proto/__init__.py


CMD ["python", "-m", "app.grpc_server"]