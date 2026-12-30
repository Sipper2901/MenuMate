"""Indkøbslisten over i REMA 1000-appen, med husstandens egne REMA-konti.

REMA har ingen officiel adgang til listerne. Her bruges de samme kald som rema1000.dk, sådan som
ha-rema1000 (Dinnsen, MIT) har kortlagt dem. Ændrer REMA dem, fejler kun afsendelsen.

Der logges ind, når listen sendes, og intet login gemmes ud over kontoen i indstillingerne.
Adgangskoden sendes kun til REMA's eget login og kommer aldrig i log, fejltekster eller attributter.
"""

from __future__ import annotations

import asyncio
import base64
import json
import logging
import uuid
from typing import TYPE_CHECKING, Any

from aiohttp import ClientError, ClientSession, ClientTimeout, CookieJar
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.aiohttp_client import async_create_clientsession
from yarl import URL

from .const import CONF_REMA_ACCOUNTS
from .engine.rema_list import changes, wanted

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .manager import MenuMateManager as _Base
else:
    _Base = object

_LOGGER = logging.getLogger(__name__)

LOGIN_HOST = "login.rema1000.dk"
LOGIN_URL = "https://cphapp.rema1000.dk/api/oauth2/login"
SITES = ("https://shop.rema1000.dk", "https://rema1000.dk")
API = "https://api.digital.rema1000.dk/api"
STORE_ID = 1  # det fælles katalog, ikke en bestemt butik
_HEADERS = {
    "Accept": "application/json",
    "X-Device": "web",
    "X-Locale": "da",
    "X-Timezone": "Copenhagen/Europe",
}
_TIMEOUT = ClientTimeout(total=30)
MAX_ACCOUNTS = 6


class RemaAppError(Exception):
    """REMA svarede ikke som ventet. Teksten er en nøgle i ``engine/i18n.py`` eller teknisk."""


class RemaLoginError(RemaAppError):
    """E-mail eller adgangskode blev afvist."""


def clean_accounts(raw: Any) -> list[dict[str, str]]:
    found = []
    for row in raw if isinstance(raw, list) else []:
        if isinstance(row, dict) and row.get("name") and row.get("email") and row.get("password"):
            found.append({k: str(row.get(k) or "") for k in ("id", "name", "email", "password")})
    return found[:MAX_ACCOUNTS]


def make_account(name: str, email: str, password: str) -> dict[str, str]:
    return {"id": uuid.uuid4().hex[:8], "name": name, "email": email, "password": password}


def _own_host(url: URL) -> bool:
    host = url.host or ""
    return url.scheme == "https" and (host == "rema1000.dk" or host.endswith(".rema1000.dk"))


class RemaApp:
    """Én REMA-konto, mens listen sendes."""

    def __init__(self, session: ClientSession, email: str, password: str) -> None:
        self._session = session
        self._email = email
        self._password = password
        self._token = ""
        self._site = ""
        self.user_id = ""

    async def login(self) -> None:
        error: Exception | None = None
        for site in SITES:
            try:
                await self._login_via(site)
            except RemaLoginError:
                raise
            except (RemaAppError, ClientError, TimeoutError, ValueError) as err:
                error = err
                _LOGGER.debug("REMA-login via %s: %s", site, type(err).__name__)
            else:
                return
        text = str(error) if isinstance(error, RemaAppError) else type(error).__name__
        raise RemaAppError(text)

    async def _login_via(self, site: str) -> None:
        # Siden starter selv OAuth-login; e-mail og adgangskode sendes til REMA's loginside.
        async with self._session.get(
            f"{site}/konto/auth",
            params={"redirect_uri": "/konto"},
            headers={"Accept": "text/html"},
            timeout=_TIMEOUT,
        ) as response:
            start = response.url
        if start.host != LOGIN_HOST:
            raise RemaAppError("rema_err_page")
        async with self._session.post(
            LOGIN_URL,
            json={"email": self._email, "password": self._password},
            headers={
                **_HEADERS,
                "X-Language": "da",
                "Origin": f"https://{LOGIN_HOST}",
                "Referer": str(start),
            },
            timeout=_TIMEOUT,
        ) as response:
            if response.status in (400, 401, 403, 422):
                raise RemaLoginError("login")
            if response.status >= 400:
                raise RemaAppError(f"HTTP {response.status}")
            data = await response.json(content_type=None)
        target = data.get("redirect_uri") if isinstance(data, dict) else None
        if not target:
            raise RemaAppError("rema_err_answer")
        url = URL(str(target))
        if url.scheme == "http":
            url = url.with_scheme("https").with_port(None)
        if not _own_host(url):
            raise RemaAppError("rema_err_redirect")
        async with self._session.get(url, headers={"Accept": "text/html"}, timeout=_TIMEOUT):
            pass
        cookie = self._session.cookie_jar.filter_cookies(URL(site)).get("access_token")
        if cookie is None or not cookie.value:
            raise RemaAppError("rema_err_login")
        self._token, self._site = cookie.value, site
        try:
            part = self._token.split(".")[1]
            claims = json.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4)))
            self.user_id = str(int(claims["sub"]))
        except (IndexError, KeyError, TypeError, ValueError) as err:
            raise RemaAppError("rema_err_login") from err

    async def _call(self, method: str, path: str, **kwargs: Any) -> Any:
        try:
            async with self._session.request(
                method,
                API + path,
                headers={
                    **_HEADERS,
                    "Authorization": f"Bearer {self._token}",
                    "Origin": self._site,
                },
                timeout=_TIMEOUT,
                **kwargs,
            ) as response:
                if response.status >= 400:
                    raise RemaAppError(f"HTTP {response.status}")
                text = await response.text()
                return json.loads(text) if text else None
        except (ClientError, TimeoutError, ValueError) as err:
            raise RemaAppError(type(err).__name__) from err

    async def primary_list(self) -> tuple[int, str, list[dict[str, Any]]]:
        """(id, navn, linjer) for den liste, appen viser først."""
        data = await self._call(
            "GET",
            f"/v3/users/{self.user_id}/shopping-lists",
            params={
                "per_page": 100,
                "include": "users,items_count",
                "sort": "-latest_activity_at",
            },
        )
        lists = (data or {}).get("data") or []
        if not lists:
            raise RemaAppError("rema_err_no_list")
        chosen = next((x for x in lists if x.get("is_primary")), lists[0])
        list_id = int(chosen["id"])
        # Kan listen ikke læses, sendes der ikke noget: ellers kunne varerne blive dobbelt.
        found = await self._call("GET", f"/v2/shoppinglists/{list_id}", params={"with": "items"})
        found = found.get("data", found) if isinstance(found, dict) else None
        items = found.get("items") if isinstance(found, dict) else None
        if isinstance(items, dict):
            items = items.get("data")
        if not isinstance(items, list):
            raise RemaAppError("rema_err_list")
        return list_id, str(chosen.get("name") or ""), [i for i in items if isinstance(i, dict)]

    async def add(self, list_id: int, name: str, amount: int, product_id: int | None) -> None:
        body: dict[str, Any] = {"amount": amount, "store_id": STORE_ID}
        if product_id:
            body["store_item_id"] = product_id
        else:
            body["name"] = name
        await self._call("POST", f"/v2/shoppinglists/{list_id}/items", json=body)

    async def update(self, list_id: int, item_id: int, amount: int) -> None:
        await self._call(
            "PATCH",
            f"/v2/shoppinglists/{list_id}/items/{item_id}",
            json={"amount": amount, "bought": False},
        )


def _session(hass: HomeAssistant) -> ClientSession:
    # Egen samling cookies: login sætter en cookie, som ikke skal deles med andre.
    return async_create_clientsession(hass, auto_cleanup=False, cookie_jar=CookieJar())


async def async_check_login(hass: HomeAssistant, email: str, password: str) -> None:
    """Prøv at logge ind. Kaster RemaLoginError eller RemaAppError."""
    session = _session(hass)
    try:
        await RemaApp(session, email, password).login()
    finally:
        session.detach()  # forbindelserne er Home Assistants egne og må ikke lukkes


class RemaAppMixin(_Base):
    def setup_rema_app(self) -> None:
        self._rema_app_lock = asyncio.Lock()
        # Konto-id -> det, der er sendt fra denne menu, så købte varer ikke kommer tilbage
        self.rema_sent: dict[str, dict[str, Any]] = {}

    @property
    def rema_accounts(self) -> list[dict[str, str]]:
        return clean_accounts(self.options.get(CONF_REMA_ACCOUNTS))

    def _rema_account(self, name: str | None) -> dict[str, str]:
        accounts = self.rema_accounts
        if not accounts:
            raise ServiceValidationError(self.tr("rema_app_none"))
        if name:
            key = name.strip().casefold()
            match = next((a for a in accounts if a["name"].casefold() == key), None)
            if match is not None:
                return match
        elif len(accounts) == 1:
            return accounts[0]
        names = ", ".join(a["name"] for a in accounts)
        raise ServiceValidationError(self.tr("rema_app_which", names=names))

    async def async_send_to_rema(
        self, account: str | None = None, everything: bool = False
    ) -> dict[str, Any]:
        """Læg de åbne varer på kontoens indkøbsliste i REMA-appen."""
        chosen = self._rema_account(account)
        lines = wanted(self.rows(), self.checked, everything=everything)
        if not lines:
            raise ServiceValidationError(self.tr("rema_app_empty"))
        async with self._rema_app_lock:
            before = self.rema_sent.get(chosen["id"]) or {}
            sent = set(before.get("lines") or []) if before.get("menu") == self.menu_id else set()
            session = _session(self.hass)
            done = added = 0
            try:
                app = RemaApp(session, chosen["email"], chosen["password"])
                await app.login()
                list_id, list_name, present = await app.primary_list()
                todo = changes(lines, present, sent)
                untouched = {x.key for x in lines} - {c.line.key for c in todo}
                sent |= untouched
                for change in todo:
                    line = change.line
                    if change.item_id is None:
                        await app.add(list_id, line.name, line.amount, line.product_id)
                        added += 1
                    else:
                        await app.update(list_id, change.item_id, line.amount)
                    sent.add(line.key)
                    done += 1
            except RemaLoginError as err:
                raise ServiceValidationError(
                    self.tr("rema_app_login", name=chosen["name"])
                ) from err
            except RemaAppError as err:
                key = "rema_app_partly" if done else "rema_app_failed"
                raise ServiceValidationError(
                    self.tr(key, err=self.tr(str(err)), n=done, count=len(lines))
                ) from err
            finally:
                session.detach()
                if done:
                    self.rema_sent[chosen["id"]] = {"menu": self.menu_id, "lines": sorted(sent)}
                    await self.async_save()
        return {
            "account": chosen["name"],
            "list": list_name,
            "added": added,
            "changed": done - added,
            "already_there": len(lines) - done,
        }
