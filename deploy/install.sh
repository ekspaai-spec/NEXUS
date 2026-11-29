#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$REPO_ROOT"

python3 -m venv .venv-airgap
.venv-airgap/bin/pip install \
    --no-index \
    --find-links=deploy/wheels \
    -r requirements.txt

echo "Kurulum tamamlandi. Baslatmak icin:"
echo "  NEXUS_JWT_SECRET='<en-az-32-karakter>' .venv-airgap/bin/uvicorn nexus.main:app --host 0.0.0.0 --port 8000"
