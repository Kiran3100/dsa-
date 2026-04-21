#!/bin/bash
set -e

OM_METADATA_DIR="/data/metadata"

echo "🔧 Ensuring metadata directory exists with correct permissions..."
mkdir -p "$OM_METADATA_DIR"
chmod 755 "$OM_METADATA_DIR" || true   # non-fatal: Docker volume root-owned, already writable

echo "🔍 Checking OM initialization..."
if [ ! -d "$OM_METADATA_DIR/om" ] || [ -z "$(ls -A $OM_METADATA_DIR/om 2>/dev/null)" ]; then
    echo "⚙️  Running ozone om --init..."
    ozone om --init
    echo "✅ OM initialized"
else
    echo "✅ OM already initialized — skipping"
fi

echo "🚀 Starting OM..."
exec ozone om