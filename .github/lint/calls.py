"""Kald med forkerte argumenter og navne, der ikke findes, også i steder testen ikke når.

Kun de fejl, som altid er rigtige fejl. Filen er ens i alle syv apps.

    python .github/lint/calls.py
"""

import subprocess
import sys
from pathlib import Path

CODES = ("call-arg", "name-defined", "used-before-def", "func-returns-value", "return", "syntax")
APP = next(Path("custom_components").glob("*/manifest.json")).parent

seen = subprocess.run(
    [sys.executable, "-m", "mypy", "--check-untyped-defs", "--no-error-summary", str(APP)],
    capture_output=True,
    text=True,
    check=False,
)
bad = [x for x in seen.stdout.splitlines() if x.endswith(tuple(f"[{c}]" for c in CODES))]
if seen.returncode not in (0, 1):  # mypy selv gik i stå
    bad.append(seen.stdout[-2000:] + seen.stderr[-2000:])
print("\n".join(bad) or f"{APP}: ingen fejl")
sys.exit(bool(bad))
