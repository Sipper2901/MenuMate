"""Hvem får MenuMates beskeder: en eller flere notify-tjenester eller -entiteter."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import selector

# Notify-tjenester, der ikke er en modtager i sig selv.
_NOT_TARGETS = {"send_message", "persistent_notification", "notify"}


def notify_targets(value: Any) -> list[str]:
    """De valgte modtagere som en liste. Ældre versioner gemte én tekst ("notify.telefon")."""
    if value is None:
        return []
    raw = [value] if isinstance(value, str) else list(value)
    result: list[str] = []
    for item in raw:
        for part in str(item).split(","):
            text = part.strip()
            if not text:
                continue
            if not text.startswith("notify."):
                text = f"notify.{text}"
            if text not in result:
                result.append(text)
    return result


def _pretty(name: str) -> str:
    text = name.removeprefix("mobile_app_").replace("_", " ").strip()
    return text[:1].upper() + text[1:] if text else name


def notify_options(hass: HomeAssistant, chosen: list[str]) -> list[selector.SelectOptionDict]:
    """Alle modtagere, Home Assistant kender: mobil-apps først, så andre tjenester og entiteter.
    Valgte modtagere, der ikke findes lige nu, kommer med, så de ikke forsvinder fra listen."""
    found: dict[str, str] = {}
    services = sorted(hass.services.async_services().get("notify", {}))
    for name in sorted(services, key=lambda n: (not n.startswith("mobile_app_"), n)):
        if name in _NOT_TARGETS:
            continue
        label = _pretty(name)
        if name.startswith("mobile_app_"):
            label = f"📱 {label}"
        found[f"notify.{name}"] = label
    for state in sorted(hass.states.async_all("notify"), key=lambda s: s.entity_id):
        found.setdefault(state.entity_id, str(state.name or state.entity_id))
    for target in chosen:
        found.setdefault(target, target)
    return [selector.SelectOptionDict(value=k, label=v) for k, v in found.items()]
