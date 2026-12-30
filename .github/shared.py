"""Tjekker, at de filer, Mate-apps'ene deler, er ens i alle syv repoer. Filen er selv en af dem.

    python .github/shared.py [gren]

En gren med samme navn i de andre repoer bruges, hvis den findes, ellers main. Så kan en fælles
ændring laves på den samme gren alle steder og blive tjekket, før den flettes ind."""

import subprocess
import sys
import tempfile
from hashlib import sha256
from pathlib import Path

OWNER = "Sipper2901"
APPS = ("BarMate", "FixMate", "MenuMate", "PostMate", "PrintMate", "RoomMate", "WattMate")
FILES = {  # filen og de apps, der ikke har den
    "custom_components/{app}/hub.py": (),
    "custom_components/{app}/post.py": (),
    "custom_components/{app}/mates.py": (),
    "custom_components/{app}/copies.py": (),
    "custom_components/{app}/problems.py": (),
    "custom_components/{app}/health.py": (),
    "custom_components/{app}/speak.py": ("BarMate", "MenuMate", "RoomMate"),
    "custom_components/{app}/diagnostics.py": ("MenuMate",),
    "custom_components/{app}/undo.py": ("RoomMate",),
    "custom_components/{app}/frontend/hub.js": (),
    "custom_components/{app}/frontend/look.js": (),
    "tests/test_hub.py": (),
    "tests/test_problems.py": (),
    "tests/test_health.py": (),
    "tests/test_undo.py": ("RoomMate",),
    "tests/test_diagnostics.py": ("MenuMate",),
    ".github/shared.py": (),
    ".github/browser/run.py": (),
    ".github/browser/stress.py": (),
    ".github/lint/eslint.config.mjs": (),
    ".github/lint/check.mjs": (),
    ".github/lint/calls.py": (),
    ".github/lint/package.json": (),
    ".github/lint/package-lock.json": (),
}
ELSEWHERE = {
    ("RoomMate", "custom_components/{app}/frontend/hub.js"): "src/hub.js",
    ("RoomMate", "custom_components/{app}/frontend/look.js"): "src/look.js",
    ("MenuMate", "tests/test_hub.py"): "tests/ha/test_hub.py",
    ("MenuMate", "tests/test_problems.py"): "tests/ha/test_problems.py",
    ("MenuMate", "tests/test_health.py"): "tests/ha/test_health.py",
    ("MenuMate", "tests/test_undo.py"): "tests/ha/test_undo.py",
}


def fetch(app: str, branch: str, folder: Path) -> Path:
    url, last = f"https://github.com/{OWNER}/{app}", None
    for name in dict.fromkeys((branch, "main")):
        call = ["git", "clone", "-q", "--depth", "1", "--branch", name, url, str(folder / app)]
        last = subprocess.run(call, capture_output=True, text=True, check=False)
        if last.returncode == 0:
            print(f"{app}: {name}")
            return folder / app
    sys.exit(f"{app} kunne ikke hentes: {last.stderr if last else ''}")


def main() -> int:
    branch, bad = (sys.argv[1:] or [""])[0] or "main", 0
    here = Path(__file__).resolve().parents[1]
    own = next((here / "custom_components").glob("*/hub.py")).parent.name
    with tempfile.TemporaryDirectory() as name:
        roots = {a: here if a.lower() == own else fetch(a, branch, Path(name)) for a in APPS}
        for file, without in FILES.items():
            seen: dict[str, list[str]] = {}
            for app, root in roots.items():
                if app not in without:
                    path = root / ELSEWHERE.get((app, file), file).format(app=app.lower())
                    key = sha256(path.read_bytes()).hexdigest() if path.exists() else "mangler"
                    seen.setdefault(key, []).append(app)
            if len(seen) > 1 or "mangler" in seen:
                bad += 1
                print(f"FORSKELLIG {file}: " + " | ".join(f"{k[:8]} {v}" for k, v in seen.items()))
    print(f"{bad} filer er forskellige" if bad else "Alle fælles filer er ens")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
