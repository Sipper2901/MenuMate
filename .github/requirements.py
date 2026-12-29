"""Skriver de pakker, testene skal bruge, i de udgaver Home Assistant selv kræver."""

import json
from pathlib import Path

import homeassistant

root = Path(homeassistant.__file__).parent
need, seen, todo = set(), set(), ["ai_task", "camera", "scene", "script", "todo", "frontend"]
while todo:  # også pakkerne til det, som AI Task bygger på
    name = todo.pop()
    file = root / "components" / name / "manifest.json"
    if name in seen or not file.exists():
        continue
    seen.add(name)
    manifest = json.loads(file.read_text())
    need.update(manifest.get("requirements", []))
    todo += manifest.get("dependencies", [])
need.update(
    x
    for x in (root / "package_constraints.txt").read_text().splitlines()
    if x.startswith("habluetooth==")
)
print("\n".join(sorted(need)))
