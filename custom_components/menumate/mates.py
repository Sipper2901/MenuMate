"""Samspillet mellem Mate-apps'ene. Filen er ens i alle syv apps.

Ingen app bruger en andens kode. Hver app melder sig her, når den starter, med de funktioner, den
tilbyder de andre, og melder sig fra, når den stopper. Derfor kan en app altid spørge, hvem der er
her lige nu, og kun vise det, der kan lade sig gøre. En fejl i én app må aldrig nå en anden.

Det, der kan tilbydes:
  today()          -> dagens overblik: {id, icon, text, note, when, level, url, entity, devices,
                      entities}. level: "now", "today", "running" eller "info"
  counts()         -> tællere: {id, name, unit ("runs" eller "hours"), value}
  shop(app, text)  -> sæt en vare på den fælles indkøbsliste
  task(data)       -> lav en opgave: {ref, name, note, thing, entities}
  thing(data, file)-> gem en købt ting med kvittering
  best(data)       -> billigste start: {hours, kwh, after, before} -> {start, end, cost, now}
  guests(data)     -> planlæg en aften med gæster: {adults, children}
  dinner()         -> de næste aftensmåltider: {day, dish, cook, people, start, minutes, options,
                      can_change, done, busy}
  set_dinner(data) -> {day} og enten cook (tom = ingen), dish (en af options) eller
                      wish (find en ny)

Til ✨-menuen (se hub.py):
  setup()          -> det, appen selv har fundet: {id, icon, text, note, done}
  use_setup(ids)   -> brug det, der blev valgt
  saved()          -> det, appen har sparet: {id, icon, text, note, month, year, guess}
  trip(on, back)   -> hjemmet på pause eller i gang igen. Svarer med linjer om, hvad der skete
  party(data)      -> gæster i aften: {adults, children, tidy}. Svarer med linjer
  night()          -> det, der mangler, før man går i seng: {icon, text}. Det fra RoomMate er det,
                      shut_down klarer
  shut_down()      -> sluk og lås
  receipt(foto, endelse) -> læg en kvittering klar. Svarer med {url} eller {did}
  backup()         -> alt i appen som en fil i sin egen mappe (se copies.py)
  look_backup(fil) -> tjek filen, og sig kort, hvad der er i den. Intet bliver ændret
  use_backup(fil)  -> skift alt i appen ud med det fra filen. Svarer med True
  find()           -> alt, man kan søge i: {icon, text, note, url, words}. words bliver ikke vist
  week()           -> det, der sker de næste syv dage: {icon, text, day, time}
  birthdays()      -> fødselsdage den næste uge: {id, name, age, day, days, text}
  boss(user)       -> må brugeren ændre appens opsætning og hente en backup ind i den? Kun for en
                      app med sine egne administratorer
  undo(key)        -> læg det slettede tilbage (se undo.py). Svarer med True
"""

from __future__ import annotations

import inspect
import logging
from collections.abc import Callable
from typing import Any

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.dispatcher import async_dispatcher_send

_LOGGER = logging.getLogger(__name__)
KEY = "mates"
APPS = "mates_apps"  # en app er kommet til eller væk
NEWS = "mates_news"  # noget er ændret i en app. Følger med: appens domæne


@callback
def join(
    hass: HomeAssistant, domain: str, name: str, url: str, **offers: Callable[..., Any]
) -> Callable[[], None]:
    """Meld appen til. Svaret melder den fra igen."""
    row = {"name": name, "url": url, "offers": offers}
    hass.data.setdefault(KEY, {})[domain] = row

    @callback
    def leave() -> None:
        if hass.data.get(KEY, {}).get(domain) is row:
            del hass.data[KEY][domain]
            async_dispatcher_send(hass, APPS)

    async_dispatcher_send(hass, APPS)
    return leave


@callback
def news(hass: HomeAssistant, domain: str) -> None:
    async_dispatcher_send(hass, NEWS, domain)


def _offer(hass: HomeAssistant, domain: str, offer: str) -> Callable[..., Any] | None:
    row = hass.data.get(KEY, {}).get(domain)
    return row["offers"].get(offer) if row else None


def has(hass: HomeAssistant, domain: str, offer: str) -> bool:
    return _offer(hass, domain, offer) is not None


def apps(hass: HomeAssistant, but: str = "") -> dict[str, dict[str, Any]]:
    """De andre apps, til skærmen."""
    rows = hass.data.get(KEY, {})
    return {
        domain: {"name": row["name"], "url": row["url"], "offers": sorted(row["offers"])}
        for domain, row in sorted(rows.items())
        if domain != but
    }


def ask(hass: HomeAssistant, offer: str, but: str = "") -> dict[str, list[dict[str, Any]]]:
    """Spørg alle, der tilbyder det. En app, der fejler, bliver sprunget over."""
    found = {}
    for domain in sorted(hass.data.get(KEY, {})):
        if domain == but or (func := _offer(hass, domain, offer)) is None:
            continue
        try:
            found[domain] = [dict(row) for row in func()]
        except Exception:  # en andens fejl må ikke vælte os
            _LOGGER.warning("%s kunne ikke svare på %s", domain, offer, exc_info=True)
    return found


async def call(hass: HomeAssistant, domain: str, offer: str, *args: Any) -> Any:
    """Bed en bestemt app om noget. None = den er her ikke, eller det gik galt."""
    if (func := _offer(hass, domain, offer)) is None:
        return None
    try:
        answer = func(*args)
        return await answer if inspect.isawaitable(answer) else answer
    except (
        ServiceValidationError
    ) as err:  # den sagde nej med en grund, så der er ingen fejl at finde
        _LOGGER.info("%s sagde nej til %s: %s", domain, offer, err)
        return None
    except Exception:  # en andens fejl må ikke vælte os
        _LOGGER.warning("%s kunne ikke udføre %s", domain, offer, exc_info=True)
        return None


@callback
def watch(
    connection: websocket_api.ActiveConnection, number: int, *stops: Callable[[], None]
) -> None:
    """Hold øje med, om siden bliver meldt fra, og sig det til den.

    Numrene begynder forfra efter en genstart. Melder en anden del af Home Assistant et gammelt
    nummer fra, kan det være vores, og så stod siden stille uden at vide det. Se follow i look.js.
    """

    @callback
    def stop() -> None:
        for leave in stops:
            leave()
        # Når forbindelsen lukker, står nummeret der endnu, og så er der ingen at sige det til
        if number not in connection.subscriptions:
            connection.send_message(websocket_api.event_message(number, None))

    connection.subscriptions[number] = stop
