#!/usr/bin/env bash
# Installs the CPU-only build of PyTorch and the libraries this project needs.
# Run once in each new Codespace:  bash setup.sh
# The default PyTorch download on Linux also pulls several gigabytes of GPU
# libraries. Codespaces has no GPU, so this script asks for the CPU build.
set -e
python -m pip install --upgrade pip
python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements.txt
python - <<'PY'
import sys
import numpy, pandas, sklearn, matplotlib, torch
print("python      ", sys.version.split()[0])
for module in (numpy, pandas, sklearn, matplotlib, torch):
    print(f"{module.__name__:12s}", module.__version__)
print("torch threads", torch.get_num_threads())
PY
