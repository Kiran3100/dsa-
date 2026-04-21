#!/bin/bash
# Run AFTER docker compose up -d
# Creates the Bronze and Silver buckets in Ozone

set -e

echo "⏳ Waiting for Ozone S3 Gateway to be ready..."
until curl -sf http://localhost:9878/ > /dev/null 2>&1; do
  echo "   ...not ready yet, retrying in 5s"
  sleep 5
done
echo "✅ Ozone S3 Gateway is up"

echo "📦 Creating Ozone volume and buckets..."

# Create a volume (top-level namespace in Ozone)
docker exec ozone-s3g ozone sh volume create /datalake \
  --user ozone_access \
  --quota 100GB

# Create Bronze bucket — raw, append-only Delta tables
docker exec ozone-s3g ozone sh bucket create /datalake/bronze

# Create Silver bucket — cleaned, merged Delta tables  
docker exec ozone-s3g ozone sh bucket create /datalake/silver

# Create Gold bucket — aggregated for BI
docker exec ozone-s3g ozone sh bucket create /datalake/gold

# Create Checkpoints bucket — Spark streaming checkpoints
docker exec ozone-s3g ozone sh bucket create /datalake/checkpoints

echo "✅ Buckets created successfully"
echo ""
echo "🔍 Verifying via S3 API..."
docker exec ozone-s3g ozone s3 ls \
  --endpoint http://localhost:9878

echo ""
echo "📋 Summary:"
echo "   Bronze  → s3a://bronze/"
echo "   Silver  → s3a://silver/"
echo "   Gold    → s3a://gold/"
echo "   Checks  → s3a://checkpoints/"
echo ""
echo "🔗 UIs:"
echo "   Ozone Manager  → http://localhost:9874"
echo "   SCM            → http://localhost:9860"
echo "   DataNode       → http://localhost:9882"