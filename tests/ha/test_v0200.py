"""0.20.0 i Home Assistant: tjenester, tema, REMA-appen og indstillingerne."""

from __future__ import annotations

import base64
import json
from unittest.mock import patch

import pytest
from homeassistant.core import SupportsResponse
from homeassistant.exceptions import ServiceValidationError
from pytest_homeassistant_custom_component.common import async_mock_service
from yarl import URL

from custom_components.menumate import rema_app
from custom_components.menumate.const import DOMAIN
from custom_components.menumate.engine.shopping import ShoppingItem

from .test_v0150 import _attrs, _do, menu  # noqa: F401

PASSWORD = "hemmeligt-kodeord"


async def test_kitchen_days_and_weekly_from_the_card(hass, setup) -> None:
    prefs = lambda: _attrs(hass)["preferences"]  # noqa: E731
    assert prefs()["kitchen"] == ["ovn", "komfur"] and not prefs()["fixed_days_on"]
    await _do(hass, "add_kitchen_item", name="Ooni Koda 16")
    await _do(hass, "remove_kitchen_item", name="Ovn")
    assert prefs()["kitchen"] == ["komfur", "Ooni Koda 16"]
    with pytest.raises(ServiceValidationError):
        await _do(hass, "add_kitchen_item", name="ooni koda 16")
    await _do(hass, "set_fixed_days", days=["fri"], text="pizza")
    await _do(hass, "set_weekly_dish", name="kylling", times=2)
    manager = setup.runtime_data
    assert manager.settings.themes == ()  # skrevet, men ikke slået til
    await _do(hass, "set_fixed_days", enabled=True)
    assert manager.settings.themes == ((4, "pizza"),)
    assert manager.settings.weekly == (("kylling", 2),)
    await _do(hass, "set_weekly_dish", name="Kylling", times=0)
    await _do(hass, "set_fixed_days", days=["fri"], text="")
    assert prefs()["weekly"] == [] and prefs()["fixed_days"] == {}


async def test_the_theme_is_for_one_menu(hass, setup, ai_calls) -> None:
    await _do(hass, "set_theme", theme="Italiensk")
    assert _attrs(hass)["preferences"]["next_theme"] == "Italiensk"
    await _do(hass, "generate_plan")
    assert "Ugens tema er: Italiensk" in ai_calls[0].data["instructions"]
    assert _attrs(hass)["preferences"]["next_theme"] == ""
    assert "Tema for ugen: Italiensk" in _attrs(hass)["notes"]
    assert all(d["why"] for d in _attrs(hass)["dinners"])
    count = len(ai_calls)
    await _do(hass, "generate_plan")
    assert "Ugens tema" not in ai_calls[count].data["instructions"]


def _token() -> str:
    claims = base64.urlsafe_b64encode(json.dumps({"sub": "42"}).encode()).decode().rstrip("=")
    return f"x.{claims}.y"


class Response:
    def __init__(self, url: str, data=None, status: int = 200) -> None:
        self.url, self.status, self._data = URL(url), status, data

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_):
        return False

    async def json(self, content_type=None):
        return self._data

    async def text(self):
        return json.dumps(self._data)


class Cookies:
    def filter_cookies(self, url):
        return {"access_token": type("C", (), {"value": _token()})()}


class Rema:
    """REMA's side og liste, som ha-rema1000 har beskrevet dem."""

    def __init__(self, target="https://shop.rema1000.dk/cb?code=1", status=200) -> None:
        self.cookie_jar = Cookies()
        self.target, self.status = target, status
        self.items: list[dict] = []
        self.calls: list[tuple] = []
        self.fail_on: int | None = None

    def detach(self) -> None:
        pass

    def get(self, url, **kw):
        self.calls.append(("GET", str(url), kw))
        if str(url).endswith("/konto/auth"):
            return Response("https://login.rema1000.dk/?x=1")
        return Response(str(url))

    def post(self, url, **kw):
        self.calls.append(("LOGIN", str(url), kw))
        return Response(url, {"redirect_uri": self.target}, self.status)

    def request(self, method, url, **kw):
        assert kw["headers"]["Authorization"] == f"Bearer {_token()}"
        self.calls.append((method, url, kw))
        if url.endswith("/users/42/shopping-lists"):
            lists = [{"id": 1, "name": "Gammel"}, {"id": 9, "name": "Indkøb", "is_primary": True}]
            return Response(url, {"data": lists})
        if method == "GET":
            return Response(url, {"id": 9, "items": self.items})
        body = kw["json"]
        if self.fail_on and self.fail_on == body.get("store_item_id"):
            return Response(url, None, 500)
        if method == "POST":
            self.items.append({"id": len(self.items) + 1, "bought": False, **body})
        else:
            row = next(i for i in self.items if str(i["id"]) == url.rsplit("/", 1)[1])
            row.update(body)
        return Response(url, {})


@pytest.fixture
def accounts(options):
    options["rema_accounts"] = [
        {"id": "a1", "name": "Ida", "email": "ida@example.com", "password": PASSWORD},
        {"id": "b2", "name": "Bo", "email": "bo@example.com", "password": PASSWORD},
    ]


@pytest.fixture
def shop(accounts, menu):  # noqa: F811
    manager = menu.runtime_data
    rema = {"store": "REMA 1000", "business_id": "r"}
    manager.shopping.items = [
        ShoppingItem("ris", 1, "kg", "1 kg ris", offer_id="rema-77", packages=1, **rema),
        ShoppingItem("løg", 500, "g", "500 g løg", offer_id="rema-78", **rema),
    ]
    return manager


async def _send(hass, **data):
    return await hass.services.async_call(
        DOMAIN, "send_to_rema_app", data, blocking=True, return_response=True
    )


async def test_the_list_goes_to_the_chosen_account_without_doubles(hass, shop, caplog) -> None:
    site = Rema()
    with patch.object(rema_app, "_session", return_value=site):
        with pytest.raises(ServiceValidationError, match="Ida, Bo"):
            await _send(hass)  # to konti: man skal vælge
        out = await _send(hass, account="bo")
        assert (out["account"], out["list"], out["added"]) == ("Bo", "Indkøb", 2)
        login = next(c for c in site.calls if c[0] == "LOGIN")
        assert login[1] == rema_app.LOGIN_URL and login[2]["json"]["email"] == "bo@example.com"
        rice = next(i for i in site.items if i.get("store_item_id") == 77)
        assert "500 g løg" in [i.get("name") for i in site.items]
        # Risen er købt i REMA-appen. Sendes listen igen, kommer den ikke tilbage.
        rice["bought"] = True
        again = await _send(hass, account="Bo")
        assert (again["added"], again["changed"], again["already_there"]) == (0, 0, 2)
        assert rice["bought"] is True and len(site.items) == 2
    # Adgangskoder og e-mails må ikke kunne ses nogen steder
    seen = caplog.text + json.dumps([s.as_dict() for s in hass.states.async_all()], default=str)
    assert PASSWORD not in seen and "example.com" not in seen
    assert _attrs(hass)["preferences"]["rema_accounts"] == ["Ida", "Bo"]


async def test_errors_are_told_and_the_login_is_never_sent_elsewhere(hass, shop) -> None:
    with (
        patch.object(rema_app, "_session", return_value=Rema(status=401)),
        pytest.raises(ServiceValidationError, match="afviste login for Ida"),
    ):
        await _send(hass, account="Ida")
    evil = Rema(target="https://rema1000.dk.evil.example/cb")
    with (
        patch.object(rema_app, "_session", return_value=evil),
        pytest.raises(ServiceValidationError, match="et uventet sted hen"),
    ):
        await _send(hass, account="Ida")
    assert not any("evil" in c[1] for c in evil.calls)
    half = Rema()
    half.fail_on = 77
    with patch.object(rema_app, "_session", return_value=half):
        with pytest.raises(ServiceValidationError, match="Kun 1 af 2"):
            await _send(hass, account="Ida")
        half.fail_on = None
        assert (await _send(hass, account="Ida"))["added"] == 1  # kun det, der manglede


async def test_several_screenshots_are_read_together(hass, menu, ai_calls) -> None:  # noqa: F811
    calls = async_mock_service(
        hass,
        "ai_task",
        "generate_data",
        response={"conversation_id": "x", "data": '{"store": "REMA 1000", "total": 50}'},
        supports_response=SupportsResponse.ONLY,
    )
    images = ["media-source://camera/1.png", {"media_content_id": "media-source://camera/2.jpg"}]
    await _do(hass, "read_receipt", image=images, remove_image=False)
    sent = calls[-1].data["attachments"]
    assert [a["media_content_type"] for a in sent] == ["image/png", "image/jpeg"]
    assert "2 billeder" in calls[-1].data["instructions"]


async def test_the_account_is_tested_before_it_is_saved(hass, setup) -> None:
    async def submit(**rema):
        flow = await hass.config_entries.options.async_init(setup.entry_id)
        data = flow["data_schema"]({k.schema: {} for k in flow["data_schema"].schema})
        data["menu"]["fixed_days"] = "fredag = pizza"
        data["menu"]["weekly"] = "2 kylling"
        data["menu"]["kitchen"] = "ovn\nkomfur"
        data["rema_app"] = rema
        return await hass.config_entries.options.async_configure(flow["flow_id"], data)

    new = {"account_name": "Ida", "email": "ida@example.com", "password": PASSWORD}
    result = await submit(account_name="Ida")
    assert result["errors"] == {"base": "rema_fields"}
    with patch.object(rema_app, "_session", return_value=Rema(status=401)):
        result = await submit(**new)
        assert result["errors"] == {"base": "rema_login"}
        assert PASSWORD not in str(result["data_schema"].schema)
    with patch.object(rema_app, "_session", return_value=Rema()):
        await submit(**new)
    await hass.async_block_till_done()
    options = setup.options
    assert [a["name"] for a in options["rema_accounts"]] == ["Ida"]
    assert options["fixed_days"] == {"4": "pizza"} and options["weekly"] == {"kylling": 2}
    assert options["kitchen"] == ["ovn", "komfur"]
    await submit(remove=[options["rema_accounts"][0]["id"]])
    await hass.async_block_till_done()
    assert setup.options["rema_accounts"] == []


async def test_what_went_wrong_at_rema_is_told_in_both_languages() -> None:
    from pathlib import Path
    from re import findall

    from custom_components.menumate.engine.i18n import MESSAGES

    code = Path(rema_app.__file__).read_text(encoding="utf-8")
    keys = set(findall(r'RemaAppError\("([^"]+)"\)', code))
    assert len(keys) >= 6
    assert keys <= set(MESSAGES["da"]) & set(MESSAGES["en"])
