"""Compatibility entry point; the full scorer-backed sweep lives in baseline.py."""

import argparse
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description="Run all baseline variants through the official validation scorer.")
    parser.add_argument("--thresholds", default="0,0.05,0.10,0.15,0.20,0.25,0.30,0.35,0.40,0.45,0.50,0.55,0.60,0.65,0.70,0.75,0.80,0.85,0.90,0.95,1.0")
    parser.add_argument("--fraud-floors", default="0.05,0.10,0.20,0.30")
    args = parser.parse_args()
    subprocess.run([
        sys.executable, str(ROOT / "src/baseline.py"), "sweep",
        "--thresholds", args.thresholds, "--fraud-floors", args.fraud_floors,
    ], cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
