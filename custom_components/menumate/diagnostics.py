"""En fejlrapport, man kan hente og dele. Den indeholder ikke navne, adgangskoder eller nøgler.

Indstillingerne tages kun med, når de er tal, ja/nej eller et fast valg. Alt det, man selv skriver,
står bare som "udfyldt" eller "tom", så en ny indstilling heller ikke kan komme med ved en fejl."""

from __future__ import annotations

import re
from typing import Any

from homeassistant.const import __version__ as HA_VERSION
from homeassistant.core import HomeAssistant
from homeassistant.loader import async_get_integration

from .const import (
    CONF_AI_ENTITY,
    CONF_AI_SPARE,
    CONF_BUDGET,
    CONF_DETAIL,
    CONF_DIETS,
    CONF_FOOD_WASTE,
    CONF_LANGUAGE,
    CONF_LEFTOVERS_DAY,
    CONF_MENU_DAYS,
    CONF_MILK,
    CONF_ORGANIC,
    CONF_PERSONS,
    CONF_REMA_ACCOUNTS,
    CONF_SPICE,
    CONF_TOWN,
    DOMAIN,
)

# Faste valg fra en liste, så de kan ikke indeholde noget personligt
CHOICES = frozenset(
    {
        CONF_AI_ENTITY,
        CONF_AI_SPARE,
        CONF_DETAIL,
        CONF_DIETS,
        CONF_FOOD_WASTE,
        CONF_LANGUAGE,
        CONF_LEFTOVERS_DAY,
        CONF_MENU_DAYS,
        CONF_MILK,
        CONF_ORGANIC,
        CONF_SPICE,
    }
)
_PRIVATE = re.compile(
    r"https?://\S+|[\w.+-]+@[\w-]+\.[\w.]+|\b\d{1,3}(?:\.\d{1,3}){3}(?::\d+)?\b", re.IGNORECASE
)


def _option(key: str, value: Any) -> Any:
    if key in CHOICES:
        return value
    if key != CONF_BUDGET and (value is None or isinstance(value, bool | int | float)):
        return value
    if isinstance(value, list | tuple | dict):
        return f"{len(value)} stk"
    return "udfyldt" if value else "tom"


def _clean(text: Any, names: list[str]) -> Any:
    """En fejltekst uden adresser og navne."""
    if not text:
        return None
    clean = _PRIVATE.sub("[skjult]", str(text))
    for name in names:
        clean = re.sub(rf"\b{re.escape(name)}\b", "[navn]", clean, flags=re.IGNORECASE)
    return clean


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: Any) -> dict[str, Any]:
    manager = entry.runtime_data
    options = entry.options
    integration = await async_get_integration(hass, DOMAIN)
    names = [str(p.get("name") or "") for p in options.get(CONF_PERSONS) or ()]
    names += [str(a.get("name") or "") for a in options.get(CONF_REMA_ACCOUNTS) or ()]
    names = sorted({n for n in (*names, str(options.get(CONF_TOWN) or "")) if n}, key=len)[::-1]
    main, spare = manager._ai_entity(), manager._spare_entity()

    def state(entity: str | None) -> str | None:
        found = hass.states.get(entity) if entity else None
        return found.state if found else None

    retry = manager.retry
    return {
        "version": str(integration.version),
        "home_assistant": HA_VERSION,
        "options": {k: _option(k, v) for k, v in sorted(options.items())},
        "ai": {
            "source": manager._ai_source(),
            "state": state(main),
            "answers": await manager._answers(main),
            "spare_state": state(spare),
            "seconds_per_dish": manager.tracker.pace,
        },
        "menu": {
            "generating": manager.generating,
            "generated_at": manager.generated_at.isoformat() if manager.generated_at else None,
            "seconds": manager.last_duration,
            "dinners": len(manager.dinners),
            "shopping": len(manager.shopping.items),
            "last_error": _clean(manager.last_error, names),
            "notes": [_clean(n, names) for n in manager.notes],
            "retry": {k: retry.get(k) for k in ("start", "tries", "at")} if retry else None,
        },
        "prices": {"rema": _clean(manager.rema.error, names), "stores": len(manager.chains)},
        "stored": {
            "pantry": len(manager.pantry.items),
            "history": len(manager.history.entries),
            "recipes": len(manager.recipes),
        },
    }
