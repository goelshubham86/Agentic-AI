#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

echo "==> Terraform fmt/validate"
terraform -chdir=infrastructure/terraform fmt -check -recursive
terraform -chdir=infrastructure/terraform init -backend=false -input=false
terraform -chdir=infrastructure/terraform validate

echo "==> Workflow JSON"
python3 - <<'PY'
import json
from pathlib import Path
for path in Path("workflows").glob("*.json"):
    data = json.loads(path.read_text())
    assert data.get("nodes"), f"{path} has no nodes"
    assert data.get("connections") is not None, f"{path} missing connections"
    print(f"valid {path}")
PY

echo "==> Python tests"
if [[ -x .venv/bin/python ]]; then
  .venv/bin/python -m pytest -q tests
else
  python3 -m pytest -q tests
fi

echo "Validation complete. No infrastructure was created."
