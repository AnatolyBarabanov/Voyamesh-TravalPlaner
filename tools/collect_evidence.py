"""
Collect testing evidence for the final submission.

Runs the four paradigm prototypes, the Python test suite and, when Racket
is installed, the rackunit checks, and saves every output as a text file in
evidence/ (one file per run, with the command, date and result).

    python tools/collect_evidence.py
"""

import os
import shutil
import subprocess
import sys
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "evidence")

RACKET = shutil.which("racket") or (
    r"C:\Program Files\Racket\racket.exe"
    if os.path.exists(r"C:\Program Files\Racket\racket.exe") else None
)
RACO = shutil.which("raco") or (
    r"C:\Program Files\Racket\raco.exe"
    if os.path.exists(r"C:\Program Files\Racket\raco.exe") else None
)

PY = sys.executable

RUNS = [
    ("01_imperative_prototype.txt", [PY, "prototypes/imperative_prototype.py"]),
    ("02_oop_prototype.txt", [PY, "prototypes/oop_prototype.py"]),
    ("03_functional_prototype.txt", [RACKET, "prototypes/functional_prototype.rkt"] if RACKET else None),
    ("03_functional_prototype_rackunit.txt", [RACO, "test", "prototypes/functional_prototype.rkt"] if RACO else None),
    ("04_declarative_prototype.txt", [PY, "prototypes/declarative_prototype.py"]),
    ("05_prototype_tests.txt", [PY, "-m", "unittest", "-v", "tests.test_prototypes"]),
    ("06_dsl_rackunit.txt", [RACO, "test", "racket/DSL_1.rkt", "racket/DSL_2.rkt"] if RACO else None),
    ("07_full_python_test_suite.txt", [PY, "-m", "unittest", "discover", "-s", "tests", "-v"]),
]


def run(name, command):
    path = os.path.join(OUT, name)
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")

    if command is None:
        text = (f"Not run on this computer ({stamp}): Racket is not installed.\n"
                "Install Racket 8+ and run this script again to record this evidence.\n")
        result = "skipped"
    else:
        completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True,
                                   encoding="utf-8", errors="replace")
        shown = " ".join(os.path.relpath(c, ROOT) if os.path.isabs(c) and c.startswith(ROOT) else
                         os.path.basename(c) if os.path.isabs(c) else c for c in command)
        text = (f"$ {shown}\n# run {stamp}, exit code {completed.returncode}\n\n"
                + completed.stdout + completed.stderr)
        result = "ok" if completed.returncode == 0 else f"exit {completed.returncode}"

    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)

    print(f"{result:>8}  {name}")


def main():
    os.makedirs(OUT, exist_ok=True)
    print(f"Saving evidence to {OUT}")
    for name, command in RUNS:
        run(name, command)


if __name__ == "__main__":
    main()
