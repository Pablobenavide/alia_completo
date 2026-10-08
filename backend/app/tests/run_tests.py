"""Run the complete backend test suite with: python app/tests/run_tests.py."""

import subprocess
import sys
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[2]


def main() -> int:
    command = [
        sys.executable,
        "-m",
        "pytest",
        "app/tests",
        *sys.argv[1:],
    ]
    return subprocess.run(command, cwd=BACKEND_ROOT, check=False).returncode


if __name__ == "__main__":
    raise SystemExit(main())
