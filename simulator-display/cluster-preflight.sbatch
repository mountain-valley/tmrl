#!/usr/bin/env bash
#SBATCH --job-name=tmrl-preflight
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --gpus=1
#SBATCH --time=00:05:00
#SBATCH --output=tmrl-preflight-%j.log

set -euo pipefail
if [[ $# != 3 ]]; then
    echo "Usage: sbatch cluster-preflight.sbatch PYTHON APPROVED_RELAY_HOST PORT" >&2
    exit 2
fi

hostname
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv
"$1" -u - "$2" "$3" <<'PY'
import socket
import sys

import torch

if not torch.cuda.is_available():
    raise SystemExit("PyTorch cannot access the allocated GPU.")
result = (torch.ones((32, 32), device="cuda") @ torch.ones((32, 32), device="cuda"))[0, 0].item()
assert result == 32.0, result
print(f"CUDA computation passed on {torch.cuda.get_device_name()}")
with socket.create_connection((sys.argv[1], int(sys.argv[2])), timeout=5):
    print("TCP connection to approved relay endpoint passed")
PY
