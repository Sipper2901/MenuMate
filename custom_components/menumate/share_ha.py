"""Del en opskrift: som tekst, der kan læses af alle, og som et link, der virker i en uge.

Linket er langt og tilfældigt, og siden viser kun den ene opskrift. ``MenuMateManager`` arver
fra klassen her."""

from __future__ import annotations

import html
import json
import secrets
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any

from aiohttp import web
from homeassistant.components.http import HomeAssistantView
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.http import KEY_HASS
from homeassistant.helpers.network import NoURLAvailableError, get_url
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .engine.ai_output import Dish
from .engine.pictures import own_picture, web_url
from .engine.webrecipe import ingredient_lines, servings_text, share_text

if TYPE_CHECKING:
    from .manager import MenuMateManager as _Base
else:
    _Base = object

SHARE_URL = "/api/menumate/share"
SHARE_DAYS = 7
MAX_SHARES = 50
HEADERS = {
    "Cache-Control": "no-store",
    "Referrer-Policy": "no-referrer",
    "X-Robots-Tag": "noindex",
    "X-Content-Type-Options": "nosniff",
    "Content-Security-Policy": (
        "default-src 'none'; style-src 'unsafe-inline'; img-src 'self' https:; "
        "base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
    ),
}
STYLE = """
:root{color-scheme:light dark}body{margin:0;font:18px/1.55 system-ui,sans-serif;background:#f6f4ef;
color:#22302a}main{max-width:680px;margin:0 auto;padding:20px 18px 48px}h1{line-height:1.2;margin:
.6em 0 .2em}h2{margin:1.4em 0 .3em;font-size:1.2em}img{width:100%;max-height:360px;object-fit:cover;
border-radius:18px}li{margin:.35em 0}.part{list-style:none;font-weight:700;margin-left:-1.2em}
.meta,footer{opacity:.75}footer{margin-top:2.5em;font-size:.85em}a{color:#12805a}
@media(prefers-color-scheme:dark){body{background:#141b18;color:#e9f0ec}a{color:#5fd3a4}}
"""


class ShareMixin(_Base):
    def load_shares(self, data: dict[str, Any]) -> None:
        self.shares: dict[str, dict[str, str]] = {}  # hemmeligheden i linket -> navn og udløb
        for token, row in (data.get("shares") or {}).items():
            if isinstance(row, dict) and len(str(token)) >= 20:
                self.shares[str(token)] = {k: str(row.get(k) or "") for k in ("name", "until")}

    def _tidy_shares(self) -> None:
        now = dt_util.utcnow()
        kept = {
            token: row
            for token, row in self.shares.items()
            if (until := dt_util.parse_datetime(row["until"])) and until > now
        }
        self.shares = dict(list(kept.items())[-MAX_SHARES:])

    def shared_recipe(self, token: str) -> Dish | None:
        self._tidy_shares()
        row = self.shares.get(token)
        return self.exact_recipe(row["name"]) if row else None

    async def async_share_recipe(self, name: str) -> dict[str, Any]:
        recipe = self.exact_recipe(name)
        if recipe is None:
            raise ServiceValidationError(self.tr("recipe_unknown", name=name))
        info = self.info_for(recipe.name)
        self._tidy_shares()
        token = next((t for t, r in self.shares.items() if r["name"] == recipe.name), None)
        if token is None:
            token = secrets.token_urlsafe(18)
        # Deles den igen, gælder linket en uge mere
        self.shares.pop(token, None)
        until: datetime = dt_util.utcnow() + timedelta(days=SHARE_DAYS)
        self.shares[token] = {"name": recipe.name, "until": until.isoformat()}
        self._tidy_shares()
        await self.async_save()
        links: list[dict[str, str]] = []
        for kind in ("external", "internal"):
            try:
                base = get_url(
                    self.hass,
                    allow_internal=kind == "internal",
                    allow_external=kind == "external",
                    allow_cloud=kind == "external",
                )
            except NoURLAvailableError:
                continue
            url = f"{base}{SHARE_URL}/{token}"
            if url not in [x["url"] for x in links]:
                links.append({"kind": kind, "url": url})
        return {
            "name": recipe.name,
            "text": share_text(recipe, info, self.language),
            "links": links,
            "until": until.isoformat(),
        }

    async def async_stop_sharing(self, name: str) -> None:
        wanted = " ".join(name.split()).casefold()
        self.shares = {t: r for t, r in self.shares.items() if r["name"].casefold() != wanted}
        await self.async_save()


def _list(lines: list[str]) -> str:
    return "".join(
        f'<li class="part">{html.escape(x[:-1])}</li>'
        if x.endswith(":")
        else f"<li>{html.escape(x)}</li>"
        for x in lines
    )


def share_page(manager: Any, recipe: Dish) -> str:
    """Siden som HTML. Opskriften ligger der også som data, så andre programmer kan hente den."""
    info, tr = manager.info_for(recipe.name), manager.tr
    lines = ingredient_lines(recipe.ingredients, info.sections)
    servings = servings_text(recipe.base_servings, manager.language)
    amount = f"{servings} {info.makes or tr('share_people')}"
    picture = info.picture if own_picture(info.picture) or web_url(info.picture) else ""
    data: dict[str, Any] = {
        "@context": "https://schema.org",
        "@type": "Recipe",
        "name": recipe.name,
        "description": recipe.description,
        "totalTime": f"PT{recipe.minutes}M",
        "recipeYield": amount,
        "recipeIngredient": lines,
        "recipeInstructions": [{"@type": "HowToStep", "text": x} for x in recipe.steps],
    }
    if picture:
        data["image"] = picture
    # "<" må ikke stå råt i et script, for så kan teksten i en opskrift afslutte det
    block = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    name = html.escape(recipe.name)
    parts = [
        f'<!doctype html><html lang="{manager.language}"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width,initial-scale=1">',
        f"<title>{name}</title><style>{STYLE}</style>",
        f'<script type="application/ld+json">{block}</script></head><body><main>',
        f'<img src="{html.escape(picture)}" alt="">' if picture else "",
        f'<h1>{name}</h1><p class="meta">{recipe.minutes} min · {html.escape(amount)}</p>',
        f"<p>{html.escape(recipe.description)}</p>" if recipe.description else "",
        f"<h2>{tr('share_ingredients')}</h2><ul>{_list(lines)}</ul>",
        f"<h2>{tr('share_steps')}</h2><ol>{_list(list(recipe.steps))}</ol>" if recipe.steps else "",
    ]
    if source := web_url(info.source):
        link = html.escape(source)
        parts.append(f'<p><a href="{link}" rel="noopener noreferrer">{tr("share_source")}</a></p>')
    elif info.source:
        parts.append(f"<p>{html.escape(info.source)}</p>")
    parts.append(f"<footer>{tr('share_footer')}</footer></main></body></html>")
    return "".join(parts)


class ShareView(HomeAssistantView):
    """Den delte opskrift. Kun den, der har linket, kan se den, og kun i en uge."""

    url = SHARE_URL + "/{token}"
    name = "api:menumate:share"
    requires_auth = False

    async def get(self, request: web.Request, token: str) -> web.Response:
        entries = request.app[KEY_HASS].config_entries.async_loaded_entries(DOMAIN)
        manager = entries[0].runtime_data if entries else None
        recipe = manager.shared_recipe(token) if manager else None
        if recipe is None:
            return web.Response(status=404, text="404", headers=HEADERS)
        return web.Response(
            text=share_page(manager, recipe), content_type="text/html", headers=HEADERS
        )
