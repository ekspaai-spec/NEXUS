#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$REPO_ROOT"

WHEEL_DIR="deploy/wheels"
mkdir -p "$WHEEL_DIR"

python3 -m pip download \
    --only-binary=:all: \
    --dest "$WHEEL_DIR" \
    -r requirements.txt

cd "$WHEEL_DIR"
sha256sum *.whl > SHA256SUMS
echo "Paket sayisi: $(ls -1 *.whl | wc -l)"
echo "Manifest: $WHEEL_DIR/SHA256SUMS"
