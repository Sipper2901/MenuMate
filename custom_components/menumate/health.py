"""Sundhedstjek til ✨-menuen: svarer det hele? Filen er ens i alle syv apps.

Her bliver intet ændret. Apps'ene, telefonerne, AI'en, backuppen, disken og loggen bliver set efter,
og hver linje er enten i orden ("ok"), galt ("bad") eller bare godt at vide ("info").
"""

from __future__ import annotations

import logging
import secrets
import shutil
import time
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers.translation import async_get_translations
from homeassistant.loader import async_get_integration

from . import post, problems

_LOGGER = logging.getLogger(__name__)
SMALL = 300 * 1024 * 1024  # er der mindre plads end det, kan data snart ikke gemmes
OLD = 15  # dage. En ugentlig backup må gerne springe én gang over
ROWS = 60
LOG = 5  # så mange linjer fra loggen


def disk(folder: str) -> tuple[int, bool]:
    """(ledig plads, kan der skrives?). Skriver en lille fil og sletter den igen."""
    file = Path(folder) / f".mates-{secrets.token_hex(4)}"
    try:
        free = shutil.disk_usage(folder).free
    except OSError:
        return 0, False
    try:
        file.write_bytes(b"ok")
        return free, file.read_bytes() == b"ok"
    except OSError:
        return free, False
    finally:
        try:
            file.unlink(missing_ok=True)
        except OSError:
            _LOGGER.debug("Prøvefilen kunne ikke slettes")


async def check_disk(hass: HomeAssistant) -> tuple[int, bool]:
    """Kan der stadig gemmes? Svaret bliver husket, så det også kan stå under Reparationer."""
    free, works = await hass.async_add_executor_job(disk, hass.config.path(".storage"))
    hass.data[problems.DISK] = not works or free < SMALL
    return free, works


def in_log(hass: HomeAssistant, names: Iterable[str]) -> list[dict[str, str]]:
    """Fejl fra vores apps i Home Assistants log det seneste døgn, de nyeste først."""
    ours, rows = tuple(f"custom_components.{n}" for n in names), []
    try:
        for row in hass.data["system_log"].records.to_list():
            name, level = str(row["name"]), str(row["level"])
            if level not in ("ERROR", "CRITICAL") or time.time() - row["timestamp"] > 24 * 3600:
                continue
            if app := next((o for o in ours if name == o or name.startswith(f"{o}.")), None):
                text = " ".join(str(row["message"][-1]).split())[:160]
                rows.append({"app": app.rpartition(".")[2], "text": text})
    except (AttributeError, IndexError, KeyError, TypeError):  # loggen er Home Assistants egen
        return []
    return rows[:LOG]


async def issues(hass: HomeAssistant, language: str, lasting: bool) -> list[dict[str, str]]:
    """Det, apps'ene selv kan se, er galt. lasting = kun det, der har varet ved."""
    rows = []
    for app, watch in sorted(hass.data.get(problems.KEY, {}).items()):
        found = watch.lasting() if lasting else watch.now()
        texts = await async_get_translations(hass, language, "issues", [app]) if found else {}
        for key, (_, names) in found.items():
            start = f"component.{app}.issues.{key.split(':')[0]}"
            out = {"id": f"{app}:{key}", "app": app}
            for part in ("title", "description"):
                text = texts.get(f"{start}.{part}", "")
                for name, value in names.items():
                    text = text.replace(f"{{{name}}}", str(value))
                out[part] = text
            if out["title"]:
                rows.append(out)
    return rows


async def look(hub: Any, names: Mapping[str, str]) -> list[dict[str, str]]:
    """Alt det, der bliver vist: {state, icon, text, note}."""
    hass, da = hub.hass, hub.danish
    rows: list[dict[str, str]] = []

    def add(state: str, icon: str, texts: tuple[str, str], notes: tuple[str, str]) -> None:
        side = 0 if da else 1
        rows.append({"state": state, "icon": icon, "text": texts[side], "note": notes[side]})

    for domain, name in names.items():
        for entry in hass.config_entries.async_entries(domain):
            if entry.disabled_by:
                continue
            version = f"v{(await async_get_integration(hass, domain)).version}"
            if entry.state is ConfigEntryState.LOADED:
                add("ok", "🧩", (name, name), (f"Kører · {version}", f"Running · {version}"))
            else:
                why = entry.reason or entry.state.value
                add("bad", "🧩", (f"{name} kører ikke", f"{name} isn't running"), (why, why))
    for row in await issues(hass, "da" if da else "en", lasting=False):
        if not row["id"].endswith(":disk"):  # den står for sig selv nedenfor
            add("bad", "🔌", (row["title"],) * 2, (row["description"],) * 2)

    if phones := sorted(set(post.phones(hass).values())):
        said = ", ".join(p.removeprefix("mobile_app_").replace("_", " ") for p in phones)
        add(
            "ok", "📱", ("Telefoner, der kan få besked", "Phones that can be notified"), (said,) * 2
        )
    else:
        add("info", "📱", ("Ingen telefoner fundet", "No phones found"),
            ("Log ind i Home Assistant-appen på telefonen for at få beskeder.",
             "Sign in to the Home Assistant app on your phone to get notifications."))  # fmt: skip
    if waiting := sum(len(r) for r in hub.brain.waiting.values()):
        add("info", "🔔", (f"Beskeder, der venter: {waiting}", f"Notifications waiting: {waiting}"),
            ("De bliver sendt, når der ikke er ro mere, eller når du er hjemme.",
             "They are sent when quiet time ends or you are home."))  # fmt: skip

    for domain in ("sensor", "binary_sensor"):
        states = hass.states.async_all(domain)
        offline = sum(s.state == "unavailable" for s in states)
        unknown = sum(s.state == "unknown" for s in states)
        if offline or unknown:
            add(
                "info",
                "📡",
                (
                    f"{domain} · utilgængelige: {offline}, ukendte: {unknown}",
                    f"{domain} · unavailable: {offline}, unknown: {unknown}",
                ),
                (
                    "Alle i hjemmet. Tjek forbindelsen og seneste måling før brug.",
                    "Across the home. Check connectivity and the last reading before use.",
                ),
            )
    lost = [s for s in hass.states.async_all("ai_task") if s.state == "unavailable"]
    for state in lost:
        add(
            "bad",
            "✨",
            (f"AI'en {state.name} svarer ikke", f"The AI {state.name} isn't answering"),
            ("Se efter den under Enheder og tjenester.", "Check it under Devices & services."),
        )
    if not lost and (found := hass.states.async_all("ai_task")):
        add(
            "ok",
            "✨",
            ("AI'en er klar", "The AI is ready"),
            (", ".join(s.name for s in found),) * 2,
        )

    last = next((row["day"] for row in hub.kept if not row.get("before")), "")
    if hub.bad:
        add("bad", "💾", ("Den sidste backup lykkedes ikke", "The last backup failed"),
            ("Åbn Backup for at se hvorfor.", "Open Backup to see why."))  # fmt: skip
    elif not hub.auto:
        add("info", "💾", ("Den ugentlige backup er slået fra", "The weekly backup is turned off"),
            ("Slå den til under Backup.", "Turn it on under Backup."))  # fmt: skip
    elif not last:
        add("info", "💾", ("Der er ingen backup endnu", "There is no backup yet"),
            ("Den første bliver lavet i nat.", "The first one will be made tonight."))  # fmt: skip
    else:
        late = hub.age(last) > OLD
        add("bad" if late else "ok", "💾", ("Ugentlig backup", "Weekly backup"),
            (f"Den nyeste er fra {last}", f"The latest is from {last}"))  # fmt: skip

    free, works = await check_disk(hass)
    room = f"{free / 1e9:.1f} GB"
    if not works:
        add("bad", "💽", ("Der kan ikke gemmes på disken", "Nothing can be saved to the disk"),
            ("Det, du ændrer nu, kan gå tabt. Se efter lageret under Indstillinger → System.",
             "What you change now may be lost. Check storage in Settings → System."))  # fmt: skip
    elif free < SMALL:
        add("bad", "💽", ("Disken er næsten fuld", "The disk is almost full"),
            (f"Der er kun {room} tilbage.", f"Only {room} left."))  # fmt: skip
    else:
        room = room.replace(".", ",") if da else room
        add("ok", "💽", ("Der kan gemmes på disken", "The disk can be saved to"),
            (f"{room} ledig", f"{room} free"))  # fmt: skip

    logged = in_log(hass, names)
    for row in logged:
        name = names[row["app"]]
        texts = (f"Fejl i loggen fra {name}", f"Error in the log from {name}")
        add("bad", "📜", texts, (row["text"],) * 2)
    if not logged:
        add("ok", "📜", ("Ingen fejl i loggen", "No errors in the log"),
            ("Det seneste døgn", "The last 24 hours"))  # fmt: skip
    order = {"bad": 0, "info": 1, "ok": 2}
    return sorted(rows, key=lambda r: order[r["state"]])[:ROWS]


async def lasting(hub: Any, names: Mapping[str, str]) -> dict[str, str]:
    """Det, der har været galt så længe, at man skal have besked: {nøgle: tekst}."""
    hass, side = hub.hass, 0 if hub.danish else 1
    language = "da" if hub.danish else "en"
    out = {r["id"]: r["title"] for r in await issues(hass, language, lasting=True)}
    for domain, name in names.items():
        for entry in hass.config_entries.async_entries(domain):
            broken = (ConfigEntryState.SETUP_ERROR, ConfigEntryState.MIGRATION_ERROR,
                      ConfigEntryState.SETUP_RETRY)  # fmt: skip
            if not entry.disabled_by and entry.state in broken:
                out[f"{domain}:off"] = (f"{name} kører ikke", f"{name} isn't running")[side]
    if hub.bad:
        out["backup"] = ("Den sidste backup lykkedes ikke", "The last backup failed")[side]
    return out
