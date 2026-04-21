#!/bin/bash
set -e

SCM_METADATA_DIR="/data/metadata"

echo "🔧 Ensuring metadata directory exists with correct permissions..."
mkdir -p "$SCM_METADATA_DIR"
chmod 755 "$SCM_METADATA_DIR" || true   # non-fatal: Docker volume root-owned, already writable

echo "🔍 Checking SCM initialization..."
if [ ! -d "$SCM_METADATA_DIR/scm" ] || [ -z "$(ls -A $SCM_METADATA_DIR/scm 2>/dev/null)" ]; then
    echo "⚙️  Running ozone scm --init..."
    ozone scm --init
    echo "✅ SCM initialized"
else
    echo "✅ SCM already initialized — skipping"
fi

echo "🚀 Starting SCM..."
exec ozone scm