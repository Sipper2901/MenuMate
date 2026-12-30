"""MenuMates del af den samlede backup af alle Mate-apps (se copies.py).

Med er alt, MenuMate husker, indstillingerne og jeres egne billeder. Adgangskoder, nøgler og
delte links er ikke med. ``MenuMateManager`` arver fra klassen her."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import TYPE_CHECKING, Any

from homeassistant.config_entries import ConfigEntryState

from . import copies
from .const import CONF_PERSONS, DOMAIN
from .engine.pictures import MAX_PICTURE, own_picture, picture_type
from .saved import SECRETS

if TYPE_CHECKING:
    from .manager import MenuMateManager as _Base
else:
    _Base = object

_LOGGER = logging.getLogger(__name__)
BACKUP = 1  # udgaven af indholdet i en backup
# Det, der passer til de andre lister og beskeder lige nu. Gamle svar ville slette eller skrive
# forkerte varer på dem, så her gælder det nuværende
LIVE = ("mirror", "mirror_entity", "external_done", "rema_sent", "told", "pushed", "store_notice",
        "shares", "away", "budget_told", "limits_told")  # fmt: skip
ONCE = ("retry",)  # var ved at ske dengang


def _pictures(state: dict[str, Any]) -> set[str]:
    """Jeres egne billeder i opskrifterne og i skraldespanden."""
    infos = [
        *(state.get("recipe_info") or {}).values(),
        *(row.get("info") or {} for row in state.get("recipe_bin") or []),
    ]
    return {name for info in infos if (name := own_picture(info.get("picture")))}


class BackupMixin(_Base):
    async def async_save_backup(self) -> Path:
        state = {k: v for k, v in self.dump().items() if k not in (*LIVE, *ONCE)}
        options = {k: v for k, v in self.entry.options.items() if k not in SECRETS}
        files = {name: self.picture_path(name) for name in self._used_pictures()}
        data = {"options": options, "state": state}
        return await copies.save(self.hass, DOMAIN, BACKUP, data, files)

    async def _open_backup(self, path: Path) -> tuple[dict[str, Any], dict[str, Any], set[str]]:
        data = await copies.load(self.hass, path, DOMAIN, BACKUP)
        try:
            options, state = data["options"], data["state"]
            if not options[CONF_PERSONS] or not all(p["id"] for p in options[CONF_PERSONS]):
                raise copies.CopyError("backup")
            return dict(options), dict(state), _pictures(state)
        except (AttributeError, LookupError, TypeError, ValueError) as err:
            raise copies.CopyError("backup") from err

    async def async_look_backup(self, path: Path) -> str:
        options, state, _ = await self._open_backup(path)
        return self.tr(
            "backup_has",
            persons=len(options[CONF_PERSONS]),
            recipes=len(state.get("recipes") or []),
            items=len(state.get("pantry") or []),
        )

    async def async_use_backup(self, path: Path) -> bool:
        """Skift alt ud, og start igen. Kan den ikke starte med det, bliver alt, som før."""
        options, state, pictures = await self._open_backup(path)
        if self.generating:
            raise copies.CopyError("busy")  # menuen, der laves nu, ville forsvinde
        entry, entries = self.entry, self.hass.config_entries
        wanted = {name: self.picture_path(name) for name in pictures}
        new = await copies.unpack(
            self.hass, path, wanted, MAX_PICTURE, lambda raw: bool(picture_type(raw))
        )
        before, before_options = self.dump(), dict(entry.options)
        if not await entries.async_unload(entry.entry_id):
            await self._delete_pictures(new)
            raise copies.CopyError("busy")
        secrets = {k: v for k, v in before_options.items() if k in SECRETS}
        kept = {k: before[k] for k in LIVE if k in before}
        await self._store.async_save({**state, **kept})
        clean = {k: v for k, v in options.items() if k not in SECRETS}
        entries.async_update_entry(entry, options={**clean, **secrets})
        await entries.async_setup(entry.entry_id)
        if entry.state is ConfigEntryState.LOADED:
            await self._delete_pictures(_pictures(before) - pictures)
            return True
        _LOGGER.error("MenuMate kunne ikke starte med backuppen, så det gamle er sat ind igen")
        await self._store.async_save(before)
        entries.async_update_entry(entry, options=before_options)
        await entries.async_reload(entry.entry_id)
        await self._delete_pictures(new)
        raise copies.CopyError("backup")
