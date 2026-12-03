"""The gate: lint, then test. Exits non-zero if either fails.

Used by CI and by the coordinator config (`gate`). Run it from anywhere:
    python scripts/check.py
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

STEPS = [
    [sys.executable, "-m", "ruff", "check", "."],
    [sys.executable, "-m", "pytest", "tests"],
]


def main() -> int:
    for step in STEPS:
        print("+", " ".join(step[1:]), flush=True)
        result = subprocess.run(step, cwd=ROOT)
        if result.returncode != 0:
            return result.returncode
    return 0


if __name__ == "__main__":
    sys.exit(main())
