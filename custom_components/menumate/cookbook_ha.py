"""Opskriftssamlingen i Home Assistant: hent, ret, bland og læg opskrifter på en dag.

``MenuMateManager`` arver fra klassen her. Motoren ligger i ``engine/cookbook.py`` og
``engine/webrecipe.py``."""

from __future__ import annotations

import asyncio
import contextlib
import ipaddress
import json
import logging
import math
import re
import socket
import uuid
from collections.abc import Iterable
from dataclasses import replace
from datetime import date, timedelta
from html import unescape
from pathlib import Path
from time import monotonic
from typing import TYPE_CHECKING, Any
from urllib.parse import urljoin, urlsplit

from aiohttp import ClientError, ClientTimeout
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util import dt as dt_util

from .const import CONF_AUTO_CONSUME, WEEKDAYS
from .engine.ai_output import BASE_SERVINGS, Dish, Ingredient
from .engine.avoid import avoided_in
from .engine.cookbook import (
    DINNER,
    KINDS,
    MAX_AHEAD_DAYS,
    MAX_BINNED,
    MAX_PEOPLE,
    TAGS,
    Binned,
    Extra,
    RecipeInfo,
    base_text,
    clean_kinds,
    clean_tags,
    exact_amount,
    exact_text,
    guess_tags,
)
from .engine.history import same_dish
from .engine.ingredients import SMALL_UNITS, is_staple, normalise_name, to_base
from .engine.lists import manual_key
from .engine.nutrition import dish_nutrition, not_counted
from .engine.pantry import PantryItem, Use, consume
from .engine.pictures import (
    clean_picture,
    own_picture,
    pack,
    picture_type,
    picture_url,
    unpack,
    web_url,
)
from .engine.recipes import MAX_RECIPES, make_recipe, recipe_from_dict, recipe_to_dict
from .engine.savings import price_dishes
from .engine.service import PlanError
from .engine.steps import scaled_steps
from .engine.webrecipe import (
    Draft,
    ingredient_lines,
    parse_recipe,
    read_page,
    read_shared,
    recipe_prompt,
    typed_lines,
)

if TYPE_CHECKING:
    from .manager import MenuMateManager as _Base
else:
    _Base = object

_LOGGER = logging.getLogger(__name__)
MAX_PAGE = 5_000_000
KEEP_USED_DAYS = 21  # som for ugens retter, se KEEP_COOKED_DAYS
FILE_KEY = "menumate_recipes"
MAX_HOPS = 6
KEEP_NEW_PICTURE = 3600  # sekunder: lagt op, men aldrig gemt på en opskrift
PICTURE_DIR = ("menumate", "pictures")  # under Home Assistants config, så det er med i backup
PAGE_TIMEOUT = ClientTimeout(total=30)
_WATER = re.compile(r"(?:^|\s)\w*vand$|\bwater$", re.IGNORECASE)
_REDIRECT = frozenset({301, 302, 303, 307, 308})


SITES = {
    "gourministeriet.dk": "Gourministeriet",
    "mummum.dk": "Mummum",
    "madmusen.dk": "Madmusen",
    "madensverden.dk": "Madens Verden",
    "www.madbanditten.dk": "Madbanditten",
}


def recipe_links(host: str, rows: list[Any]) -> list[dict[str, str]]:
    """Only links on the responding recipe site, never markup from search results."""
    links: dict[str, str] = {}
    for row in rows[:10]:
        if not isinstance(row, dict):
            continue
        link, title = row.get("url"), row.get("title")
        if not isinstance(link, str) or not isinstance(title, str) or len(link) > 1500:
            continue
        try:
            url = urlsplit(link)
        except ValueError:
            continue
        domain = host.removeprefix("www.")
        if (
            url.scheme != "https"
            or url.netloc not in (domain, "www." + domain)
            or not url.path
            or "\\" in link
        ):
            continue
        if title.strip():
            links[link] = unescape(title.strip())[:160]
    return [{"source": SITES[host], "url": link, "title": title} for link, title in links.items()][
        :5
    ]


async def search_recipes(
    hass: HomeAssistant, query: str, sources: list[str] | None = None
) -> dict[str, Any]:
    """One explicit lookup, independent timeouts, no account or pantry data."""
    session = async_get_clientsession(hass)

    async def one(host: str) -> list[dict[str, str]] | None:
        try:
            async with session.get(
                f"https://{host}/wp-json/wp/v2/search",
                params={"search": query, "per_page": "5"},
                allow_redirects=False,
                timeout=ClientTimeout(total=7),
            ) as response:
                if response.status != 200:
                    return None
                body = bytearray()
                async for chunk in response.content.iter_chunked(16384):
                    body.extend(chunk)
                    if len(body) > 131072:
                        return None
                rows = json.loads(body)
                return recipe_links(host, rows) if isinstance(rows, list) else None
        except (ClientError, TimeoutError, ValueError, RecursionError):
            return None

    sites = {host: name for host, name in SITES.items() if sources is None or name in sources}
    groups = await asyncio.gather(*(one(host) for host in sites))
    return {
        "results": [item for group in groups if group for item in group],
        "unavailable": [
            name for name, group in zip(sites.values(), groups, strict=True) if group is None
        ],
    }


async def is_public_host(host: str, port: int) -> bool:
    """Kun rigtige hjemmesider: et link må ikke kunne nå enheder på hjemmenetværket."""
    try:
        found = await asyncio.get_running_loop().getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except (OSError, UnicodeError):
        return False
    addresses = [ipaddress.ip_address(str(x[4][0]).split("%")[0]) for x in found]
    return bool(addresses) and all(a.is_global for a in addresses)


class CookbookMixin(_Base):
    def setup_cookbook(self) -> None:
        self.recipes: list[Dish] = []  # jeres egne opskrifter
        self.recipe_info: dict[str, RecipeInfo] = {}  # opskriftens navn -> type, mærker, link
        self.recipe_bin: list[Binned] = []  # slettede opskrifter, den nyeste først
        self.extras: list[Extra] = []  # opskrifter lagt på en dag ved siden af menuen
        # Det, opskrifterne og "ret fra køl" har brugt af lageret: "dato|id" -> varerne
        self.side_used: dict[str, list[PantryItem]] = {}
        self.extra_rows: dict[str, str] = {}  # vare -> teksten, der står på listen for den
        self.shares: dict[str, dict[str, str]] = {}
        self.recipe_draft: Draft | None = None
        self.recipe_job: dict[str, Any] | None = None
        # Stiger, når samlingen ændres, så kortet ved, det skal hente igen (også efter en genstart).
        self.recipe_rev = int(dt_util.utcnow().timestamp())
        self._recipe_lock = asyncio.Lock()
        self._pictures: set[str] = set()  # billedfilerne, samlingen brugte sidst
        # Lagt op, men ikke gemt på en opskrift endnu -> hvornår
        self._new_pictures: dict[str, float] = {}
        self._extras_changed = False  # ændret, mens en menu blev lavet

    def load_cookbook(self, data: dict[str, Any]) -> None:
        self.recipes = [
            r for r in (recipe_from_dict(d) for d in data.get("recipes") or []) if r is not None
        ]
        info = data.get("recipe_info") or {}
        self.recipe_info = {
            r.name: RecipeInfo.from_dict(info[r.name]) for r in self.recipes if r.name in info
        }
        self.recipe_bin = []
        for raw in data.get("recipe_bin") or []:
            try:
                recipe = recipe_from_dict(raw["recipe"])
                if recipe is not None:
                    deleted = date.fromisoformat(raw["deleted"])
                    info_ = RecipeInfo.from_dict(raw.get("info"))
                    self.recipe_bin.append(Binned(str(raw["id"]), recipe, info_, deleted))
            except (KeyError, TypeError, ValueError):
                continue
        self.load_shares(data)
        self._pictures = self._used_pictures()
        self._tidy_bin(dt_util.now().date())
        self.extras = []
        for raw in data.get("extras") or []:
            try:
                self.extras.append(Extra.from_dict(raw))
            except (KeyError, TypeError, ValueError):
                continue
        self.side_used = {}
        for key, items in (data.get("side_used") or {}).items():
            with contextlib.suppress(KeyError, TypeError, ValueError):
                self.side_used[str(key)] = [PantryItem.from_dict(i) for i in items]
        self.extra_rows = {str(k): str(v) for k, v in (data.get("extra_rows") or {}).items()}

    def save_cookbook(self) -> dict[str, Any]:
        return {
            "recipes": [recipe_to_dict(r) for r in self.recipes],
            "recipe_info": {k: v.to_dict() for k, v in self.recipe_info.items()},
            "recipe_bin": [
                {
                    "id": b.id,
                    "recipe": recipe_to_dict(b.recipe),
                    "info": b.info.to_dict(),
                    "deleted": b.deleted.isoformat(),
                }
                for b in self.recipe_bin
            ],
            "shares": self.shares,
            "extras": [e.to_dict() for e in self.extras],
            "extra_rows": self.extra_rows,
            "side_used": {k: [i.to_dict() for i in v] for k, v in self.side_used.items()},
        }

    async def _cookbook_changed(self) -> None:
        self.recipe_rev += 1
        await self.async_save()
        self.notify()
        await self._drop_pictures()

    # --- jeres egne billeder ----------------------------------------------------------

    def picture_path(self, name: str) -> Path:
        return Path(self.hass.config.path(*PICTURE_DIR, name))

    def _used_pictures(self) -> set[str]:
        infos = [*self.recipe_info.values(), *(b.info for b in self.recipe_bin)]
        return {name for i in infos if (name := own_picture(i.picture))}

    async def _drop_pictures(self) -> None:
        """Slet de filer, som ingen opskrift bruger mere, heller ikke i skraldespanden.

        Kun filer, samlingen selv har brugt, bliver slettet: kunne samlingen ikke læses ved
        starten, må billederne ikke forsvinde."""
        used = self._used_pictures()
        gone, self._pictures = self._pictures - used, used
        old = {n for n, at in self._new_pictures.items() if monotonic() - at > KEEP_NEW_PICTURE}
        self._new_pictures = {n: at for n, at in self._new_pictures.items() if n not in used | old}
        await self._delete_pictures(gone | old - used)

    async def _delete_pictures(self, names: Iterable[str]) -> None:
        paths = [self.picture_path(n) for n in names]

        def delete() -> None:
            for path in paths:
                try:
                    path.unlink(missing_ok=True)
                except OSError as err:
                    _LOGGER.warning("Billedet %s kunne ikke slettes: %s", path.name, err)

        if paths:
            await self.hass.async_add_executor_job(delete)

    async def async_add_picture(self, data: bytes) -> str:
        """Gem et billede, og giv adressen. Det hører først til en opskrift, når den gemmes."""
        kind = picture_type(data)
        if not kind:
            raise ServiceValidationError(self.tr("picture_bad"))
        name = f"{uuid.uuid4().hex}.{kind}"
        path = self.picture_path(name)

        def write() -> None:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)

        try:
            await self.hass.async_add_executor_job(write)
        except OSError as err:
            raise HomeAssistantError(self.tr("picture_failed", err=err)) from err
        self._new_pictures[name] = monotonic()
        return picture_url(name)

    def _known_picture(self, value: str) -> str:
        """Billedet, medmindre det er en af jeres egne filer, der er slettet i mellemtiden."""
        name = own_picture(value)
        if name and name not in self._used_pictures() | self._new_pictures.keys():
            return ""
        return clean_picture(value)

    # --- samlingen ------------------------------------------------------------------

    def info_for(self, name: str) -> RecipeInfo:
        return self.recipe_info.get(name) or RecipeInfo()

    def exact_recipe(self, name: str) -> Dish | None:
        wanted = " ".join(str(name).split()).casefold()
        return next((r for r in self.recipes if r.name.casefold() == wanted), None)

    def find_recipe(self, name: str) -> Dish | None:
        """Opskriften med det navn. Aftensmad findes også, når navnet er skrevet lidt anderledes;
        "Chokoladekage" og "Chokoladekage med hindbær" er derimod to forskellige kager."""
        return self.exact_recipe(name) or next(
            (
                r
                for r in self.recipes
                if self.info_for(r.name).is_dinner and same_dish(r.name, name)
            ),
            None,
        )

    def dinner_recipes(self) -> tuple[Dish, ...]:
        """De opskrifter, den automatiske madplan må bruge: aftensmad med et antal personer."""
        return tuple(
            r for r in self.recipes if (info := self.info_for(r.name)).is_dinner and not info.makes
        )

    async def async_add_recipe(
        self,
        name: str,
        minutes: int,
        ingredients: str,
        steps: str = "",
        description: str = "",
        *,
        overwrite: bool = False,
        servings: float | None = None,
        makes: str = "",
        kind: str | Iterable[str] = DINNER,
        tags: Iterable[str] | None = None,
        favorite: bool | None = None,
        source: str = "",
        picture: str | None = None,
        replaces: str = "",
    ) -> Dish:
        """Gem en egen opskrift. Ingredienserne skrives én pr. linje, fx "400 g pasta", og en
        linje som "Creme:" er overskrift for dem, der følger. Med ``replaces`` rettes en, der er.
        Uden ``picture`` beholder den det billede, den har; en tom tekst fjerner det."""
        name = " ".join(str(name).split())
        if len(name) < 2:
            raise ServiceValidationError(self.tr("recipe_parse"))
        found, sections, unread = typed_lines(ingredients)
        if unread:
            raise ServiceValidationError(self.tr("recipe_line", line=unread[0]))
        if not found:
            raise ServiceValidationError(self.tr("recipe_parse"))
        recipe = make_recipe(
            name, minutes, found, steps, description, servings=servings or BASE_SERVINGS
        )
        old = self.info_for(replaces or name)
        kinds = clean_kinds(kind)
        info = RecipeInfo(
            kinds=kinds,
            tags=guess_tags(name, [i.name for i in found], kinds)
            if tags is None
            else clean_tags(tags),
            favorite=old.favorite if favorite is None else favorite,
            source=" ".join(source.split())[:500],
            picture=old.picture if picture is None else self._known_picture(picture),
            makes=" ".join(makes.split())[:30],
            sections=sections,
        )
        await self._store_recipe(recipe, overwrite=overwrite, info=info, replaces=replaces)
        return recipe

    async def _store_recipe(
        self,
        recipe: Dish,
        *,
        overwrite: bool,
        info: RecipeInfo | None = None,
        replaces: str = "",
    ) -> None:
        before = self.exact_recipe(replaces) if replaces else None
        if replaces and before is None:
            raise ServiceValidationError(self.tr("recipe_unknown", name=replaces))
        dinner = (info or RecipeInfo()).is_dinner
        clash = self.find_recipe(recipe.name) if dinner else self.exact_recipe(recipe.name)
        if clash is before:
            clash = None
        if clash is not None and not overwrite:
            raise ServiceValidationError(self.tr("recipe_exists", name=clash.name))
        gone = [r for r in (before, clash) if r is not None]
        if not gone and len(self.recipes) >= MAX_RECIPES:
            raise ServiceValidationError(self.tr("recipe_full", n=MAX_RECIPES))
        if info is None:
            info = self.info_for(gone[0].name) if gone else RecipeInfo()
            sections = info.sections
            info = replace(
                info,
                sections=sections if len(sections) == len(recipe.ingredients) else (),
                tags=info.tags or guess_tags(recipe.name, [i.name for i in recipe.ingredients]),
            )
        if clash is not None:  # en anden opskrift bliver skrevet over: den kan hentes tilbage
            self._to_bin(clash)
        for old in gone:
            self.recipe_info.pop(old.name, None)
        self.recipes = [r for r in self.recipes if not any(r is g for g in gone)] + [recipe]
        self.recipes.sort(key=lambda r: r.name.casefold())
        self.recipe_info[recipe.name] = info
        await self._cookbook_changed()

    async def async_remove_recipe(self, name: str) -> None:
        recipe = self.find_recipe(name)
        if recipe is None:
            raise ServiceValidationError(self.tr("recipe_unknown", name=name))
        self._to_bin(recipe)
        self.recipes = [r for r in self.recipes if r is not recipe]
        self.recipe_info.pop(recipe.name, None)
        await self._cookbook_changed()

    # --- skraldespanden --------------------------------------------------------------

    def _to_bin(self, recipe: Dish) -> None:
        today = dt_util.now().date()
        self._tidy_bin(today)
        item = Binned(uuid.uuid4().hex[:12], recipe, self.info_for(recipe.name), today)
        self.recipe_bin = [item, *self.recipe_bin][:MAX_BINNED]

    def _tidy_bin(self, today: date) -> bool:
        """Fjern dem, der har ligget der længe nok."""
        kept = [b for b in self.recipe_bin if b.days_left(today) > 0]
        changed = len(kept) != len(self.recipe_bin)
        self.recipe_bin = kept
        return changed

    def _binned(self, recipe_id: str) -> Binned:
        self._tidy_bin(dt_util.now().date())
        found = next((b for b in self.recipe_bin if b.id == recipe_id), None)
        if found is None:
            raise ServiceValidationError(self.tr("recipe_not_binned"))
        return found

    async def async_restore_recipe(self, recipe_id: str) -> str:
        """Hent en slettet opskrift tilbage. Er navnet taget i mellemtiden, får den et nyt."""
        item = self._binned(recipe_id)
        if len(self.recipes) >= MAX_RECIPES:
            raise ServiceValidationError(self.tr("recipe_full", n=MAX_RECIPES))
        name = self._free_name(item.recipe.name, self.tr("recipe_restored"))
        self.recipes = [*self.recipes, replace(item.recipe, name=name)]
        self.recipes.sort(key=lambda r: r.name.casefold())
        self.recipe_info[name] = item.info
        self.recipe_bin = [b for b in self.recipe_bin if b is not item]
        await self._cookbook_changed()
        return name

    async def async_delete_binned(self, recipe_id: str) -> None:
        item = self._binned(recipe_id)
        self.recipe_bin = [b for b in self.recipe_bin if b is not item]
        await self._cookbook_changed()

    def _free_name(self, wanted: str, word: str) -> str:
        """Navnet, eller "navn (ord)", "navn (ord 2)" ..., hvis det er taget."""
        name, n = wanted, 1
        while self.exact_recipe(name) is not None:
            name = f"{wanted} ({word}{f' {n}' if n > 1 else ''})"
            n += 1
        return name

    # --- gem i en fil, og hent igen ----------------------------------------------------

    async def async_recipes_file(self) -> str:
        """Alle opskrifter med jeres egne billeder som tekst til en fil."""
        paths = {n: self.picture_path(n) for n in self._used_pictures()}

        def read() -> dict[str, str]:
            found = {}
            for name, path in paths.items():
                with contextlib.suppress(OSError):  # væk: opskriften gemmes uden billedet
                    found[name] = pack(path.read_bytes())
            return found

        return self.recipes_file(await self.hass.async_add_executor_job(read))

    def recipes_file(self, images: dict[str, str] | None = None) -> str:
        """Alle opskrifter som tekst til en fil. Kan læses igen med ``async_load_recipes``."""
        images = images or {}

        def image(recipe: Dish) -> dict[str, str]:
            data = images.get(own_picture(self.info_for(recipe.name).picture))
            return {"image": data} if data else {}

        return json.dumps(
            {
                FILE_KEY: 1,
                "saved": dt_util.now().date().isoformat(),
                "recipes": [
                    {**recipe_to_dict(r), "info": self.info_for(r.name).to_dict(), **image(r)}
                    for r in self.recipes
                ],
            },
            ensure_ascii=False,
            indent=1,
        )

    @staticmethod
    def _from_file(raw: Any) -> tuple[Dish, RecipeInfo] | None:
        """Én opskrift fra filen. Filen kan være rettet i hånden, så intet tages for givet."""
        if not isinstance(raw, dict):
            return None
        try:
            recipe = recipe_from_dict(raw)
            info = RecipeInfo.from_dict(raw.get("info"))
        except (AttributeError, OverflowError, TypeError, ValueError):
            return None
        if recipe is None or not recipe.ingredients:
            return None
        numbers = [recipe.base_servings, *(i.amount for i in recipe.ingredients)]
        name = " ".join(recipe.name.split())[:120]
        if len(name) < 2 or not all(math.isfinite(n) and n > 0 for n in numbers):
            return None
        if not all(i.name for i in recipe.ingredients):
            return None
        recipe = replace(recipe, name=name, minutes=max(1, min(recipe.minutes, 100_000)))
        if len(info.sections) != len(recipe.ingredients):
            info = replace(info, sections=())
        return recipe, info

    async def async_load_recipes(self, text: str) -> dict[str, int]:
        """Hent opskrifter fra en gemt fil. Intet, der er her i forvejen, bliver ændret:
        den samme opskrift springes over, og en anden med samme navn får et nyt."""
        try:
            data = json.loads(text)
            rows = data["recipes"] if data[FILE_KEY] else None
        except (KeyError, TypeError, ValueError, RecursionError):
            rows = None
        if not isinstance(rows, list):
            raise ServiceValidationError(self.tr("recipe_file_bad"))
        count = {"added": 0, "same": 0, "failed": 0}
        for raw in rows:
            found = self._from_file(raw)
            if found is None:
                count["failed"] += 1
                continue
            recipe, info = found
            if any(
                replace(r, name=recipe.name) == recipe
                for r in self.recipes
                if r.name.casefold() == recipe.name.casefold()
                or r.name.casefold().startswith(f"{recipe.name.casefold()} (")
            ):
                count["same"] += 1
            elif len(self.recipes) >= MAX_RECIPES:
                count["failed"] += 1
            else:
                image = unpack(raw.get("image"))
                picture = self._known_picture(info.picture)
                if image and not picture:  # filen er fra en anden Home Assistant
                    try:
                        picture = await self.async_add_picture(image)
                    except HomeAssistantError as err:
                        _LOGGER.warning("Billedet til %s blev ikke gemt: %s", recipe.name, err)
                info = replace(info, picture=picture)
                name = self._free_name(recipe.name, self.tr("recipe_from_file"))
                self.recipes.append(replace(recipe, name=name))
                self.recipe_info[name] = info
                count["added"] += 1
        if count["added"]:
            self.recipes.sort(key=lambda r: r.name.casefold())
            await self._cookbook_changed()
        return count

    def avoided(self, dish: Dish) -> list[str]:
        """Det i retten, I har skrevet under "Undgå"."""
        return [x for x in self.avoid if avoided_in(dish, [x])]

    async def async_mark_recipe(
        self,
        name: str,
        *,
        favorite: bool | None = None,
        kind: str | Iterable[str] | None = None,
        tags: Iterable[str] | None = None,
    ) -> None:
        recipe = self.exact_recipe(name)
        if recipe is None:
            raise ServiceValidationError(self.tr("recipe_unknown", name=name))
        info = self.info_for(recipe.name)
        self.recipe_info[recipe.name] = replace(
            info,
            favorite=info.favorite if favorite is None else favorite,
            kinds=info.kinds if kind is None else clean_kinds(kind),
            tags=info.tags if tags is None else clean_tags(tags),
        )
        await self._cookbook_changed()

    async def async_save_as_recipe(self, day: date) -> Dish:
        """Gem dagens ret fra menuen som egen opskrift, så den kan komme igen."""
        dinner = next((d for d in self.dinners if d.day == day), None)
        if dinner is None:
            known = ", ".join(d.day.isoformat() for d in self.dinners) or "-"
            raise ServiceValidationError(self.tr("no_such_day", day=day.isoformat(), known=known))
        recipe = replace(dinner.dish, own=True)
        await self._store_recipe(recipe, overwrite=True)
        return recipe

    def recipes_state(self) -> list[dict[str, Any]]:
        """Kort udgave til sensoren. Kortet henter resten med ``get_recipes``."""
        return [
            {
                "name": r.name,
                "minutes": r.minutes,
                "kind": self.info_for(r.name).kind,
                "kinds": list(self.info_for(r.name).kinds),
            }
            for r in self.recipes
        ]

    def cookbook(self) -> dict[str, Any]:
        """Hele samlingen til kortet."""
        lang = 0 if self.language == "da" else 1
        return {
            "rev": self.recipe_rev,
            "recipes": [
                {
                    **self.info_for(r.name).to_dict(),
                    "name": r.name,
                    "minutes": r.minutes,
                    "servings": r.base_servings,
                    "description": r.description,
                    "ingredients": ingredient_lines(r.ingredients, self.info_for(r.name).sections),
                    "shown": self._shown(r.ingredients, 1.0),
                    "quantities": [i.to_dict() for i in r.ingredients],
                    "steps": list(r.steps),
                    "avoid": self.avoided(r),
                    "allergy": self.allergy_hits(r),
                    "nutrition": dish_nutrition(r),
                    "not_counted": not_counted(r),
                    "on_menu": self.info_for(r.name).is_dinner and not self.info_for(r.name).makes,
                }
                for r in self.recipes
            ],
            "bin": [
                {
                    "id": b.id,
                    "name": b.recipe.name,
                    "kind": b.info.kind,
                    "kinds": list(b.info.kinds),
                    "picture": b.info.picture,
                    "deleted": b.deleted.isoformat(),
                    "days_left": left,
                }
                for b in self.recipe_bin
                if (left := b.days_left(dt_util.now().date())) > 0
            ],
            "kinds": [{"value": k, "label": v[lang]} for k, v in KINDS.items()],
            "tags": [{"value": t[0], "label": t[lang]} for t in TAGS],
            "draft": self.recipe_draft.to_dict() if self.recipe_draft else None,
        }

    def _shown(self, items: Iterable[Ingredient], factor: float) -> list[str]:
        return [exact_text(i, factor, self.language) for i in items]

    # --- hent en opskrift ------------------------------------------------------------

    def _recipe_step(self, state: str, text: str) -> None:
        self.recipe_job = {"state": state, "text": text, "at": dt_util.now().isoformat()}
        self._push()

    async def async_import_recipe(
        self,
        *,
        url: str = "",
        images: list[str] | None = None,
        text: str = "",
        structured_only: bool = False,
    ) -> dict[str, Any]:
        """Læs en opskrift fra et link, billeder eller tekst, og læg den klar som udkast.

        Intet gemmes i samlingen, før man selv har set udkastet igennem."""
        if self._recipe_lock.locked():
            for image in images or ():
                await self._remove_media(image)
            raise ServiceValidationError(self.tr("recipe_busy"))
        async with self._recipe_lock:
            try:
                self._recipe_step("reading", self.tr("recipe_reading"))
                if images:
                    draft = await self._read_images(images)
                elif text:
                    draft = await self._read_text(text)
                else:
                    draft = await self._read_link(url, structured_only=structured_only)
            except HomeAssistantError as err:
                self._recipe_step("failed", str(err))
                raise
            except BaseException:
                self._recipe_step("failed", self.tr("recipe_stopped"))
                raise
            self.recipe_draft = draft
            self.recipe_rev += 1
            self._recipe_step("done", self.tr("recipe_ready", name=draft.name or "?"))
            return draft.to_dict()

    async def async_clear_draft(self) -> None:
        if self._recipe_lock.locked():
            raise ServiceValidationError(self.tr("recipe_busy"))
        self.recipe_draft, self.recipe_job = None, None
        self.recipe_rev += 1
        self.notify()

    async def _read_images(self, images: list[str]) -> Draft:
        attachments = [
            {
                "media_content_id": image,
                "media_content_type": "image/png"
                if image.lower().endswith(".png")
                else "image/jpeg",
            }
            for image in images
        ]
        try:
            answer = await self.ask_ai(
                recipe_prompt(self.language, images=len(images)), attachments
            )
        except PlanError as err:
            raise ServiceValidationError(self.tr("recipe_ai_failed", err=err)) from err
        finally:
            for image in images:
                await self._remove_media(image)
        draft = self._parse_answer(answer)
        if draft is None:
            raise ServiceValidationError(self.tr("recipe_unreadable"))
        return draft

    async def _read_text(self, text: str) -> Draft:
        """En opskrift fra en besked. Er den delt fra MenuMate, skal der ingen AI til."""
        if draft := read_shared(text):
            return draft
        self._recipe_step("reading", self.tr("recipe_reading_ai"))
        try:
            answer = await self.ask_ai(recipe_prompt(self.language, text=text))
        except PlanError as err:
            raise ServiceValidationError(self.tr("recipe_ai_failed", err=err)) from err
        if (draft := self._parse_answer(answer)) is None:
            raise ServiceValidationError(self.tr("recipe_unreadable"))
        return draft

    @staticmethod
    def _parse_answer(answer: str) -> Draft | None:
        try:
            return parse_recipe(answer)
        except (ValueError, TypeError) as err:
            _LOGGER.debug("Opskriften kunne ikke læses: %s", err)
            return None

    async def _read_link(self, url: str, *, structured_only: bool = False) -> Draft:
        url = str(url or "").strip()
        if url and "://" not in url:
            url = f"https://{url}"
        if not web_url(url):
            raise ServiceValidationError(self.tr("recipe_bad_link"))
        source, final = await self._fetch_page(url)
        page = await self.hass.async_add_executor_job(read_page, source, final)
        if page.draft is not None:
            page.draft.source = url
            return page.draft
        # Siden har ikke opskriften som data: AI'en læser teksten.
        draft = None
        if not structured_only and len(page.text) > 80:
            self._recipe_step("reading", self.tr("recipe_reading_ai"))
            try:
                answer = await self.ask_ai(recipe_prompt(self.language, text=page.text))
            except PlanError as err:
                _LOGGER.debug("AI'en kunne ikke læse siden: %s", err)
            else:
                draft = self._parse_answer(answer)
        if draft is None:
            # Så skriver man selv. Navnet og linket er da på plads.
            draft = Draft(name=re.split(r"\s+[|–—-]\s+", page.title)[0][:120])
        draft.source, draft.picture = url, page.picture
        return draft

    async def _fetch_page(self, url: str) -> tuple[str, str]:
        """Sidens kilde og den adresse, den endte på."""
        session = async_get_clientsession(self.hass)
        try:
            for _ in range(MAX_HOPS):
                parts = urlsplit(url)
                host = parts.hostname or ""
                port = parts.port or (443 if parts.scheme == "https" else 80)
                if parts.scheme not in ("http", "https") or not await is_public_host(host, port):
                    raise ServiceValidationError(self.tr("recipe_bad_link"))
                async with session.get(
                    url,
                    allow_redirects=False,
                    timeout=PAGE_TIMEOUT,
                    headers={
                        "Accept": "text/html,application/xhtml+xml",
                        "Accept-Language": "da,en;q=0.7",
                    },
                ) as response:
                    if response.status in _REDIRECT and response.headers.get("Location"):
                        url = urljoin(url, response.headers["Location"])
                        continue
                    if response.status != 200:
                        raise ServiceValidationError(
                            self.tr("recipe_page_failed", err=f"HTTP {response.status}")
                        )
                    body = b""
                    async for chunk in response.content.iter_chunked(65536):
                        body += chunk
                        if len(body) > MAX_PAGE:
                            raise ServiceValidationError(
                                self.tr("recipe_page_failed", err="> 5 MB")
                            )
                    declared = re.search(rb"charset=[\"']?([\w-]+)", body[:3000])
                    charset = response.charset or (declared.group(1).decode() if declared else "")
                    try:
                        return body.decode(charset or "utf-8", errors="replace"), url
                    except LookupError:
                        return body.decode("utf-8", errors="replace"), url
        except (ClientError, TimeoutError, ValueError) as err:
            raise ServiceValidationError(
                self.tr("recipe_page_failed", err=str(err) or type(err).__name__)
            ) from err
        raise ServiceValidationError(self.tr("recipe_page_failed", err="redirect"))

    # --- læg en opskrift på en dag -----------------------------------------------------

    def open_extras(self) -> list[Extra]:
        """Dem, der stadig skal købes ind til."""
        today = dt_util.now().date()
        return [e for e in self.extras if e.day >= today and not e.done and not e.shopped]

    @property
    def has_plan(self) -> bool:
        return bool(self.dinners or self.open_extras())

    def extra_dinner_dates(self) -> list[date]:
        """Dage, hvor I selv har valgt aftensmaden. Dem springer en ny menu over."""
        today = dt_util.now().date()
        return [e.day for e in self.extras if e.kind == DINNER and e.day >= today]

    def _extra(self, extra_id: str) -> Extra:
        found = next((e for e in self.extras if e.id == extra_id), None)
        if found is None:
            raise ServiceValidationError(self.tr("extra_unknown"))
        return found

    async def _extras_updated(self) -> None:
        """Regn listen om. Er en menu ved at blive lavet, sker det, når den er færdig."""
        self._sync_extra_rows()
        if self._lock.locked():
            self._extras_changed = True
            await self.async_save()
            self.notify()
            return
        await self._recount(self.dinners, quiet=True)

    async def preview_web_week(
        self, links: list[dict[str, str]], people: int, budget: float
    ) -> dict:
        """Read at most seven public recipe pages after an explicit request. No AI or writes."""
        today = dt_util.now().date()
        recent = {
            e.dish.casefold()
            for e in self.history.entries
            if today - timedelta(days=21) <= e.served_on
        }
        recent.update(
            e.dish.name.casefold() for e in self.extras if today - timedelta(days=21) <= e.day
        )
        occupied = {d.day for d in self.dinners} | set(self.settings.skip_dates)
        days = [d for i in range(7) if (d := today + timedelta(days=i)) not in occupied]
        deals = {
            i.name.casefold()
            for i in self.shopping.items
            if i.on_offer and (not i.valid_until or i.valid_until >= today)
        }
        order = sorted(
            links, key=lambda x: sum(y["source"] == x["source"] for y in links[: links.index(x)])
        )
        gate = asyncio.Semaphore(3)

        async def read(row):
            try:
                async with gate, asyncio.timeout(8):
                    draft = await self._read_link(row["url"], structured_only=True)
                if (
                    draft.missing
                    or draft.unread
                    or draft.makes
                    or draft.kind != DINNER
                    or draft.name.casefold() in recent
                    or len(draft.ingredients) > 80
                    or len(draft.steps) > 80
                ):
                    return None
                dish = make_recipe(
                    draft.name,
                    draft.minutes or 1,
                    draft.ingredients,
                    draft.steps,
                    servings=draft.servings or 1,
                )
                if self.avoided(dish) or self.allergy_hits(dish):
                    return None
                return dish, row["url"]
            except (
                TimeoutError,
                HomeAssistantError,
                ValueError,
                TypeError,
                OverflowError,
                ClientError,
            ):
                return None

        found = await asyncio.gather(*(read(x) for x in order[:7])) if days else []
        picks = {d.name: (d, url) for d, url in filter(None, found)}
        costs = price_dishes(
            [d for d, url in picks.values()],
            people,
            self.pantry,
            {},
            prices=self._price_book(today),
            language=self.language,
            staples=self.staples,
        )
        ranked = []
        for d, url in picks.values():
            stock = sum(bool(self.pantry.find(i.name)) for i in d.ingredients)
            offers = sum(i.name.casefold() in deals for i in d.ingredients)
            cost = round(costs[d.name].estimated, 2)
            ranked.append((-(stock + offers), cost, d.name, stock, offers, url))
        rows = []
        dishes = {}
        total = 0.0
        for _, cost, name, stock, offers, url in sorted(ranked):
            if len(rows) >= len(days):
                break
            if budget and total + cost > budget:
                continue
            dish = picks[name][0]
            day = days[len(rows)]
            if self.allergy_hits(dish, day):
                continue
            rows.append(
                {
                    "name": name,
                    "date": day.isoformat(),
                    "url": url,
                    "price": cost,
                    "stock": stock,
                    "offers": offers,
                    "steps": list(dish.steps),
                    "ingredients": self._shown(dish.ingredients, people / dish.base_servings),
                }
            )
            dishes[name] = dish
            total += cost
        code = uuid.uuid4().hex
        previews = getattr(self, "_web_previews", {})
        self._web_previews = {k: v for k, v in list(previews.items())[-7:] if v[0] > monotonic()}
        if rows:
            self._web_previews[code] = (monotonic() + 900, people, dishes)
        return {"rows": rows, "code": code, "total": round(total, 2), "people": people}

    async def async_recipe_week(
        self, rows: list[dict[str, Any]], people: float, preview: str = ""
    ) -> list[str]:
        """Validate the entire selection before adding any dinners or recounting groceries."""
        if self._lock.locked():
            raise ServiceValidationError(self.tr("busy"))
        occupied = {d.day for d in self.dinners} | set(self.settings.skip_dates)
        candidates = {r.name: r for r in self.dinner_recipes()}
        if preview:
            cached = getattr(self, "_web_previews", {}).get(preview)
            if not cached or cached[0] < monotonic() or people != cached[1]:
                raise ServiceValidationError(self.tr("week_changed"))
            candidates = cached[2]
        today = dt_util.now().date()
        pending = []
        for row in rows:
            recipe = candidates.get(row["name"])
            day = row["date"]
            if (
                not recipe
                or day in occupied
                or not today <= day <= today + timedelta(days=6)
                or not 0 < people <= MAX_PEOPLE
                or self.avoided(recipe)
            ):
                raise ServiceValidationError(self.tr("week_changed"))
            self.refuse_unsafe(recipe, day)
            occupied.add(day)
            pending.append(Extra(uuid.uuid4().hex[:8], day, recipe, people, DINNER, ""))
        if preview:
            self._web_previews.pop(preview, None)
        self.extras.extend(pending)
        self.extras.sort(key=lambda e: e.day)
        if not self.shopping.items:
            self.list_stale = False
        await self._extras_updated()
        return [e.id for e in pending]

    async def async_plan_recipe(
        self,
        name: str,
        day: date,
        people: float,
        *,
        replace_dinner: bool = False,
        kind: str | None = None,
    ) -> str:
        """Læg en opskrift på en dag til ``people``, og sæt varerne på indkøbslisten.

        Har opskriften flere typer, siger ``kind``, hvad den er den dag. Er den aftensmaden,
        springer en ny menu dagen over."""
        recipe = self.exact_recipe(name)
        if recipe is None:
            raise ServiceValidationError(self.tr("recipe_unknown", name=name))
        today = dt_util.now().date()
        if not today <= day <= today + timedelta(days=MAX_AHEAD_DAYS):
            raise ServiceValidationError(self.tr("extra_day", n=MAX_AHEAD_DAYS))
        if not 0 < people <= MAX_PEOPLE:
            raise ServiceValidationError(self.tr("extra_people", n=MAX_PEOPLE))
        self.refuse_unsafe(recipe, day)
        replaced = replace_dinner and any(d.day == day for d in self.dinners)
        if replaced and self._lock.locked():
            raise ServiceValidationError(self.tr("busy"))
        if replaced:  # kan retten ikke tages af, må opskriften heller ikke blive lagt på
            self.check_unstash(day)
        info = self.info_for(recipe.name)
        as_kind = kind if kind in info.kinds else info.kind
        extra = Extra(uuid.uuid4().hex[:8], day, recipe, float(people), as_kind, info.makes)
        self.extras.append(extra)
        self.extras.sort(key=lambda e: e.day)
        if not self.shopping.items and self.list_stale:
            # Listen er slettet. Nu beder man om en ny, så den skal laves igen.
            self.list_stale = False
        if replaced:
            await self.async_remove_dish(day)
        else:
            await self._extras_updated()
        return extra.id

    async def async_unplan_recipe(self, extra_id: str) -> None:
        extra = self._extra(extra_id)
        self._give_back(extra)
        self.extras = [e for e in self.extras if e is not extra]
        await self._extras_updated()

    def note_used(self, key: str, items: list[PantryItem], day: date) -> None:
        """Husk, hvad der blev brugt, så "Tjek, at det passer" ikke tror, det er forsvundet."""
        oldest = (dt_util.now().date() - timedelta(days=KEEP_USED_DAYS)).isoformat()
        self.side_used = {k: v for k, v in self.side_used.items() if k >= oldest}
        if items:
            self.side_used[f"{day.isoformat()}|{key}"] = items

    def all_used(self) -> dict[str, list[PantryItem]]:
        """Alt, maden har brugt af lageret, pr. dag: ugens menu og det ved siden af."""
        return {**self.cooked, **self.side_used}

    def _give_back(self, extra: Extra) -> None:
        self.side_used = {
            k: v for k, v in self.side_used.items() if k.partition("|")[2] != extra.id
        }
        for item in extra.taken:
            self.pantry.add(PantryItem.from_dict(item))
        extra.taken = []

    def _take(self, extra: Extra) -> None:
        uses = [
            Use(i.match_name, i.amount, i.unit)
            for i in self.settings.adapt(extra.scaled()).ingredients
            if i.amount > 0
        ]
        taken = consume(self.pantry, uses)
        extra.taken = [i.to_dict() for i in taken]
        # Er kagen bagt før dagen, er varerne brugt i dag.
        self.note_used(extra.id, taken, min(extra.day, dt_util.now().date()))

    async def async_extra_done(self, extra_id: str, done: bool = True) -> None:
        """Den er lavet: træk det brugte fra lageret, og køb ikke ind til den mere."""
        extra = self._extra(extra_id)
        if extra.done == done:
            return
        extra.done = done
        if done:
            self._take(extra)
        else:
            self._give_back(extra)
        await self._extras_updated()

    async def async_new_day_extras(self, today: date | None = None, *, recount: bool = True) -> int:
        """Dage, der er gået: træk varerne fra lageret, og fjern opskriften fra dagen.

        Varerne til dem skal ikke købes mere, så listen regnes om. Under opstarten (``recount``
        er falsk) er der måske ikke net endnu; så viser kortet, at listen kan regnes om."""
        today = today or dt_util.now().date()
        if self._tidy_bin(today):
            await self._cookbook_changed()
        past = [e for e in self.extras if e.day < today]
        if not past:
            return 0
        for extra in past:
            if not extra.done and self.options.get(CONF_AUTO_CONSUME, True):
                self._take(extra)
        self.extras = [e for e in self.extras if e.day >= today]
        coming = self.open_extras() or any(d.day >= today for d in self.dinners)
        if recount or not coming:
            await self._extras_updated()
        else:
            self._sync_extra_rows()
            self._pantry_changed()
            await self.async_save()
            self.notify()
        return len(past)

    def settle_extras(self, rows: Iterable[Any]) -> None:
        """Før en ny menu: er alt til en opskrift krydset af, skal det ikke købes igen.

        Lægges købte varer på lageret, dækker de selv opskriften, når listen laves."""
        if self.bought_to_pantry:
            return
        listed = [(normalise_name(r.item.name), r.key) for r in rows if r.item is not None]
        for extra in self.open_extras():
            names = {
                normalise_name(i.match_name)
                for i in self.settings.adapt(extra.scaled()).ingredients
            }
            mine = [key in self.checked for name, key in listed if name in names]
            extra.shopped = bool(mine) and all(mine)

    # --- har I det hjemme? ---------------------------------------------------------------

    def _extra_items(self, extra: Extra) -> list[dict[str, Any]]:
        """Hver vare til opskriften, og hvor den kommer fra.

        ``buy``: står på listen. ``staple``: en af jeres faste varer. ``pantry``: på lageret."""
        found: dict[str, dict[str, Any]] = {}
        listed: dict[str, bool] = {}
        for item in self.shopping.items:
            key = normalise_name(item.name)
            listed[key] = listed.get(key, True) and item.covered_by_pantry
        for i in self.settings.adapt(extra.scaled()).ingredients:
            key = normalise_name(i.match_name)
            if _WATER.search(i.match_name):
                continue
            if is_staple(i.match_name, self.settings.staples):
                status = "staple"
            elif key in listed:
                status = "pantry" if listed[key] else "buy"
            else:
                status = "pantry" if self.pantry.find(i.match_name) else "buy"
            row = found.setdefault(
                key, {"name": i.name, "key": key, "status": status, "amounts": {}, "small": []}
            )
            base = None if i.unit in SMALL_UNITS or i.unit == "knsp" else to_base(i.amount, i.unit)
            if base is not None:
                row["amounts"][base.unit] = row["amounts"].get(base.unit, 0.0) + base.value
            elif i.unit != "knsp":
                row["small"].append(exact_amount(i.amount, i.unit, self.language))
        return list(found.values())

    def _need_text(self, row: dict[str, Any], *, small: bool = True) -> str:
        parts = [base_text(amount, unit, self.language) for unit, amount in row["amounts"].items()]
        if small:
            parts += row["small"]
        amount = " + ".join(p.strip() for p in parts if p.strip())
        return f"{amount} {row['name']}".strip()

    def _answer(self, extra: Extra, key: str) -> bool | None:
        """Svaret på varen. Er den købt siden, har I den."""
        have = extra.answers.get(key)
        if have is False and (text := self.extra_rows.get(key)):
            row = manual_key(text)
            if row in self.checked or all(manual_key(t) != row for t in self.manual_items):
                return True  # krydset af, eller slettet på listen
        return have

    def extra_state(self, extra: Extra) -> dict[str, Any]:
        rows = self._extra_items(extra)
        cost = self.dish_costs.get(extra.key)
        check = [
            {
                "key": r["key"],
                "text": self._need_text(r),
                "status": r["status"],
                "have": self._answer(extra, r["key"]),
            }
            for r in rows
            if r["status"] != "buy" or r["key"] in extra.answers
        ]
        return {
            "id": extra.id,
            "date": extra.day.isoformat(),
            "weekday": WEEKDAYS[self.language][extra.day.weekday()],
            "dish": extra.dish.name,
            "kind": extra.kind,
            "minutes": extra.dish.minutes,
            "people": extra.people,
            "servings": extra.dish.base_servings,
            "makes": extra.makes,
            "done": extra.done,
            "shopped": extra.shopped,
            "ingredients": self._shown(extra.dish.ingredients, extra.factor),
            "steps": scaled_steps(extra.dish, extra.factor, self.language, exact_amount),
            "avoid": self.avoided(extra.dish),
            "allergy": self.allergy_hits(extra.dish, extra.day),
            "nutrition": dish_nutrition(extra.dish),
            "estimated_cost": cost.estimated if cost else None,
            "check": [] if extra.done else check,
            "unanswered": 0 if extra.done else sum(1 for c in check if c["have"] is None),
        }

    def extras_state(self) -> list[dict[str, Any]]:
        return [self.extra_state(e) for e in self.extras]

    async def async_answer_extra(self, extra_id: str, have: bool, key: str | None = None) -> None:
        """Svar på "Har I det hjemme?". Mangler det, kommer det på indkøbslisten.

        Uden ``key`` gælder svaret alt det, der ikke er svaret på."""
        extra = self._extra(extra_id)
        keys = [c["key"] for c in self.extra_state(extra)["check"]]
        if key is not None:
            if key not in keys:
                raise ServiceValidationError(self.tr("extra_item", name=key))
            extra.answers[key] = have
        else:
            for k in keys:
                extra.answers.setdefault(k, have)
        self._sync_extra_rows()
        await self.async_save()
        self.notify()

    def _sync_extra_rows(self) -> None:
        """Det, der mangler til opskrifterne, står én gang pr. vare med den samlede mængde."""
        needed: dict[str, dict[str, Any]] = {}
        for old_key, text in list(self.extra_rows.items()):
            row = manual_key(text)
            if row in self.checked:
                # Købt: så har I det, og rækken bliver stående, til I selv rydder listen.
                for extra in self.extras:
                    if extra.answers.get(old_key) is False:
                        extra.answers[old_key] = True
                self.extra_rows.pop(old_key)
            elif not any(manual_key(t) == row for t in self.manual_items):
                self.extra_rows.pop(old_key)  # slettet på listen
                for extra in self.extras:
                    if extra.answers.get(old_key) is False:
                        extra.answers[old_key] = True
        for extra in self.extras:
            if extra.done or False not in extra.answers.values():
                continue
            for row in self._extra_items(extra):
                if extra.answers.get(row["key"]) is not False:
                    continue
                total = needed.setdefault(row["key"], {**row, "amounts": {}, "small": []})
                for unit, amount in row["amounts"].items():
                    total["amounts"][unit] = total["amounts"].get(unit, 0.0) + amount
        wanted = {k: self._need_text(r, small=False) for k, r in needed.items()}
        for key, text in list(self.extra_rows.items()):
            if wanted.get(key) != text:
                self.remove_manual(manual_key(text))
                self.extra_rows.pop(key)
        for key, text in wanted.items():
            if key not in self.extra_rows:
                self.add_manual(text, self.staple_store())
                self.extra_rows[key] = text
