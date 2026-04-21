FROM python:3.9-slim

# Install Java (required for Spark)
RUN apt-get update && \
    apt-get install -y default-jdk procps && \
    apt-get clean

# Set environment variables
ENV JAVA_HOME=/usr/lib/jvm/default-java
ENV PYSPARK_PYTHON=python3
ENV PYTHONPATH=/app/framework/dsai-f2/dataprocessing/pipelines

WORKDIR /app

# Copy dependency definition
COPY framework/dsai-f2/dataprocessing/pipelines/etl/pyproject.toml .

# Install dependencies
RUN pip install .

# Copy source code
COPY framework/dsai-f2/dataprocessing/pipelines/etl /app/framework/dsai-f2/dataprocessing/pipelines/etl

# Entrypoint script
COPY framework/dsai-f2/dataprocessing/pipelines/etl/entrypoint.sh /app/entrypoint.sh
RUN chmod +x /app/entrypoint.sh

ENTRYPOINT ["/app/entrypoint.sh"]
