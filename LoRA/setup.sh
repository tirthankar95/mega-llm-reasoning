#!/bin/bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

curl -LsSf https://astral.sh/uv/install.sh | sh
source "$HOME/.local/bin/env"
uv venv "$HOME/lpuzz" --python=python3.12.3
source "$HOME/lpuzz/bin/activate"
uv pip install -r requirements.txt
python3 -m terraform_aws.get_models
python3 main.py