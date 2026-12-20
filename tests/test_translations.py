"""Dansk og engelsk skal have de samme nøgler, og alle tjenester skal være oversat."""

import json
from pathlib import Path

import yaml

BASE = Path(__file__).resolve().parent.parent / "custom_components" / "menumate"


def _keys(tree, prefix=""):
    if isinstance(tree, dict):
        for key, value in tree.items():
            yield from _keys(value, f"{prefix}{key}.")
    else:
        yield prefix.rstrip(".")


def _load(lang: str) -> dict:
    return json.loads((BASE / "translations" / f"{lang}.json").read_text(encoding="utf-8"))


def test_same_keys_in_both_languages():
    assert set(_keys(_load("da"))) == set(_keys(_load("en")))


def test_every_service_field_is_translated():
    services = yaml.safe_load((BASE / "services.yaml").read_text(encoding="utf-8"))
    for lang in ("da", "en"):
        translated = _load(lang)["services"]
        for name, spec in services.items():
            assert translated[name]["name"], (lang, name)
            assert translated[name]["description"], (lang, name)
            for field in spec.get("fields", {}):
                assert translated[name]["fields"][field]["name"], (lang, name, field)


def test_manifest_and_hacs_json():
    manifest = json.loads((BASE / "manifest.json").read_text(encoding="utf-8"))
    hacs = json.loads((BASE.parent.parent / "hacs.json").read_text(encoding="utf-8"))
    assert manifest["domain"] == "menumate"
    assert list(manifest)[:2] == ["domain", "name"]
    assert list(manifest)[2:] == sorted(list(manifest)[2:])
    assert hacs["name"] == manifest["name"]
