
# Fixed Dockerfile
FROM flink:1.18.0-scala_2.12-java11

USER root

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    python3 python3-pip python3-dev gcc g++ make curl && \
    ln -sf /usr/bin/python3 /usr/bin/python && \
    rm -rf /var/lib/apt/lists/*

RUN mkdir -p /opt/flink/lib && \
    curl -o /opt/flink/lib/flink-connector-kafka.jar \
    https://repo1.maven.org/maven2/org/apache/flink/flink-connector-kafka/3.0.1-1.18/flink-connector-kafka-3.0.1-1.18.jar && \
    curl -o /opt/flink/lib/kafka-clients.jar \
    https://repo1.maven.org/maven2/org/apache/kafka/kafka-clients/3.4.0/kafka-clients-3.4.0.jar && \
    curl -o /opt/flink/lib/flink-python.jar \
    https://repo1.maven.org/maven2/org/apache/flink/flink-python/1.18.0/flink-python-1.18.0.jar

COPY app/ /app/
COPY protos/ /protos/

WORKDIR /app

COPY requirements.txt .

# ✅ pip3 only — no python3.10 anywhere
RUN pip3 install --no-cache-dir -r requirements.txt && \
    pip3 install --no-cache-dir grpcio grpcio-tools

# ✅ python3 -m pip guarantees pip and python3 are the SAME binary
RUN python3 -m pip install --upgrade pip && \
    python3 -m pip install --no-cache-dir setuptools && \
    python3 -c "import pkg_resources; print('✅ pkg_resources OK')"
    
RUN mkdir -p /app/grpc_generated && \
    # ✅ Topic proto
    python3 -m grpc_tools.protoc \
        -I/protos \
        --python_out=/app/grpc_generated \
        --grpc_python_out=/app/grpc_generated \
        /protos/topic.proto && \
    sed -i 's/^import topic_pb2 as topic__pb2/from . import topic_pb2 as topic__pb2/' \
        /app/grpc_generated/topic_pb2_grpc.py && \
    # ✅ Sentiment proto
    python3 -m grpc_tools.protoc \
        -I/protos \
        --python_out=/app/grpc_generated \
        --grpc_python_out=/app/grpc_generated \
        /protos/sentiment.proto && \
    sed -i 's/^import sentiment_pb2 as sentiment__pb2/from . import sentiment_pb2 as sentiment__pb2/' \
        /app/grpc_generated/sentiment_pb2_grpc.py && \
    # ✅ NER proto
    python3 -m grpc_tools.protoc \
        -I/protos \
        --python_out=/app/grpc_generated \
        --grpc_python_out=/app/grpc_generated \
        /protos/ner.proto && \
    sed -i 's/^import ner_pb2 as ner__pb2/from . import ner_pb2 as ner__pb2/' \
        /app/grpc_generated/ner_pb2_grpc.py && \
    # ✅ Anomaly proto
    python3 -m grpc_tools.protoc \
        -I/protos \
        --python_out=/app/grpc_generated \
        --grpc_python_out=/app/grpc_generated \
        /protos/anomaly.proto && \
    sed -i 's/^import anomaly_pb2 as anomaly__pb2/from . import anomaly_pb2 as anomaly__pb2/' \
        /app/grpc_generated/anomaly_pb2_grpc.py && \
    # ✅ Vision proto
    python3 -m grpc_tools.protoc \
        -I/protos \
        --python_out=/app/grpc_generated \
        --grpc_python_out=/app/grpc_generated \
        /protos/vision.proto && \
    sed -i 's/^import vision_pb2 as vision__pb2/from . import vision_pb2 as vision__pb2/' \
        /app/grpc_generated/vision_pb2_grpc.py && \
    # ✅ Update __init__.py to export all five
    printf "from . import topic_pb2\nfrom . import topic_pb2_grpc\nfrom . import sentiment_pb2\nfrom . import sentiment_pb2_grpc\nfrom . import ner_pb2\nfrom . import ner_pb2_grpc\nfrom . import anomaly_pb2\nfrom . import anomaly_pb2_grpc\nfrom . import vision_pb2\nfrom . import vision_pb2_grpc\n" \
        > /app/grpc_generated/__init__.py && \
    touch /app/__init__.py && \
    echo "✅ All proto files generated"

ENV PYTHONPATH="${PYTHONPATH}:/app"
ENV PYFLINK_PYTHON=python3
