#!/usr/bin/env bash
# Crea el entorno y genera el cliente a partir de los .proto.
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv .venv
.venv/bin/pip install -q -r requirements.txt
mkdir -p gen
.venv/bin/python -m grpc_tools.protoc -Isdk/proto --python_out=gen --grpc_python_out=gen \
  sdk/proto/sc/game/telemetry/v1/*.proto
echo "Listo."
