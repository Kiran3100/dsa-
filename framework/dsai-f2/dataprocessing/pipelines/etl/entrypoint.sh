#!/bin/bash
set -e

# Default values if not provided via env vars
ENV=${ENV:-dev}
JOB_NAME=${JOB_NAME:-example_job}

echo "Starting ETL Job: $JOB_NAME in $ENV environment"

# Run the python application
python -m etl.src.main --env $ENV --job-name $JOB_NAME
