"""Er AI'en klar? Og hvem tager over, hvis den ikke er?

En lokal AI (Ollama) kan være slukket eller gået ned, uden at Home Assistant ved det. Derfor
spørges den om et livstegn, før den får en opgave: det tager et øjeblik i stedet for mange minutter.
Er der valgt en reserve-AI, tager den over. Den er helt valgfri; uden den kommer der en tydelig
besked, og den automatiske menu prøver igen senere.

``MenuMateManager`` arver fra klassen her."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

import aiohttp
from homeassistant.const import CONF_URL, STATE_UNAVAILABLE
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import CONF_AI_ENTITY, CONF_AI_SPARE
from .engine.service import PlanError

if TYPE_CHECKING:
    from .manager import MenuMateManager as _Base
else:
    _Base = object

_LOGGER = logging.getLogger(__name__)
PING_SECONDS = 10
PING_TRIES = 2  # en travl computer kan være et øjeblik om at svare


class SpareMixin(_Base):
    def setup_spare(self) -> None:
        self.spare_active = False  # reserven har taget over i det, der laves nu

    def _spare_entity(self) -> str | None:
        """Reserve-AI'en, hvis der er valgt en, og den ikke er den samme som den almindelige."""
        spare = self.options.get(CONF_AI_SPARE) or None
        return spare if spare != self.options.get(CONF_AI_ENTITY) else None

    async def _answers(self, entity: str | None) -> bool:
        """Er AI'en i live? Kan det ikke afgøres, er svaret ja, og så siger opgaven selv til."""
        if not entity:
            return True
        state = self.hass.states.get(entity)
        if state is not None and state.state == STATE_UNAVAILABLE:
            return False
        known = er.async_get(self.hass).async_get(entity)
        if known is None or known.platform != "ollama" or not known.config_entry_id:
            return True
        entry = self.hass.config_entries.async_get_entry(known.config_entry_id)
        url = str({**entry.data, **entry.options}.get(CONF_URL) or "") if entry else ""
        if not url:
            return True
        # Kun et livstegn: der sendes hverken nøgle eller indhold med.
        session = async_get_clientsession(self.hass, verify_ssl=False)
        for _ in range(PING_TRIES):
            try:
                async with session.get(
                    f"{url.rstrip('/')}/api/version",
                    timeout=aiohttp.ClientTimeout(total=PING_SECONDS),
                ) as response:
                    if response.status < 500:
                        return True
                    _LOGGER.debug("AI'en svarede med fejl %s", response.status)
            except (aiohttp.ClientError, TimeoutError, ValueError) as err:
                _LOGGER.debug("AI'en svarede ikke: %s", err or type(err).__name__)
        return False

    async def async_pick_ai(self) -> str | None:
        """Den AI, der skal have næste opgave. ``PlanError``, hvis ingen af dem svarer."""
        main, spare = self._ai_entity(), self._spare_entity()
        if self.spare_active and spare:
            return spare
        if await self._answers(main):
            return main
        if spare and await self._answers(spare):
            self._use_spare(spare)
            return spare
        state = self.hass.states.get(main) if main else None
        raise PlanError(self.tr("ai_down", name=state.name if state else main))

    def _use_spare(self, spare: str) -> None:
        _LOGGER.warning("Den almindelige AI svarer ikke, så %s tager over", spare)
        self.log_event(self.tr("ai_spare_log"))
        if self.generating:  # resten af menuen laves af reserven; næste gang prøves den gamle først
            self.spare_active = True
            self.tracker.use(self._ai_source(spare))
