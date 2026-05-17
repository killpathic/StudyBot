#!/usr/bin/env bash
# One-shot setup for a new contributor. Idempotent. Fails loudly.
set -euo pipefail

cd "$(dirname "$0")/.."
ROOT="$(pwd)"
echo "[setup] Repo root: $ROOT"

# 1. Python venv (override interpreter with PYTHON=/path/to/python)
PY="${PYTHON:-python3.11}"
if ! command -v "$PY" >/dev/null 2>&1; then
  echo "[setup] ERROR: interpreter '$PY' not found. Set PYTHON=/path/to/python3.11." >&2
  exit 1
fi
if [[ ! -d .venv ]]; then
  echo "[setup] Creating .venv with $PY"
  "$PY" -m venv .venv
else
  echo "[setup] .venv exists, reusing"
fi
# shellcheck disable=SC1091
source .venv/bin/activate
python -m pip install --upgrade pip

# 2. Dependencies
echo "[setup] Installing requirements.txt"
pip install -r requirements.txt

# 3. Pre-commit hooks
echo "[setup] Installing pre-commit hooks"
pre-commit install
if [[ ! -f .secrets.baseline ]]; then
  echo "[setup] Creating detect-secrets baseline"
  detect-secrets scan > .secrets.baseline
fi

# 4. .env
if [[ ! -f .env ]]; then
  echo "[setup] Copying .env.example to .env (fill in your keys)"
  cp .env.example .env
fi

# 5. Docker build
if command -v docker >/dev/null 2>&1; then
  echo "[setup] docker compose build"
  docker compose build
else
  echo "[setup] WARNING: docker not found — skipping image build"
fi

echo "[setup] Done."
