"""Beskedhjernen og ✨-menuen. Filen er ens i alle syv apps."""

import asyncio
import json
import os
import shutil
import tempfile
import zipfile
from datetime import timedelta
from importlib import import_module
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from homeassistant.core import CoreState
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

ROOT = next(p for p in Path(__file__).parents if (p / "custom_components").is_dir())
APP = next((ROOT / "custom_components").glob("*/hub.py")).parent.name
copies, hub, mates, post = (
    import_module(f"custom_components.{APP}.{x}") for x in ("copies", "hub", "mates", "post")
)
PHONE = "mobile_app_anna"
JPG = b"\xff\xd8\xff\xe0 foto"


@pytest.fixture
async def menu(hass):
    entry = MockConfigEntry(domain="test")
    entry.add_to_hass(hass)
    menu = await hub.attach(hass, entry)
    yield menu
    for unload in entry._on_unload or []:
        unload()


@pytest.fixture
def sent(hass):
    return async_mock_service(hass, "notify", PHONE)


def say(text, tag="", **more):
    return {"title": "App", "message": text, "data": {"tag": tag, **more}}


def quiet_now():
    now = dt_util.now()
    return {
        "quiet": True,
        "from": f"{now - timedelta(minutes=5):%H:%M}",
        "to": f"{now + timedelta(minutes=5):%H:%M}",
    }


async def test_everything_is_sent_at_once_until_someone_asks_for_quiet(hass, menu, sent):
    await post.send(hass, PHONE, say("Vasken er færdig"))
    assert [c.data["message"] for c in sent] == ["Vasken er færdig"]


async def test_quiet_at_night_gathers_but_smoke_gets_through(hass, menu, sent):
    await menu.brain.change(quiet_now())
    await post.send(hass, PHONE, say("Vasken er færdig", "a"))
    await post.send(hass, PHONE, say("Vasken er stadig færdig", "a"))  # afløser den første
    await post.send(hass, PHONE, say("Pakken er her", "b"))
    await post.send(hass, PHONE, say("Skal vasken starte?", "c", actions=[{"action": "x"}]))
    assert sent == []
    await post.send(hass, PHONE, say("Røg i køkkenet"), "now")
    assert [c.data["message"] for c in sent] == ["Røg i køkkenet"]
    await menu.brain.change({"quiet": False})
    assert len(sent) == 3
    both, asks = sent[1].data, sent[2].data
    assert "stadig færdig" in both["message"] and "Pakken" in both["message"]
    assert both["message"].count("•") == 2
    assert asks["data"]["actions"]  # knapperne må ikke forsvinde i en samlet besked
    assert menu.brain.waiting == {}


async def test_a_message_that_is_no_longer_true_is_not_sent_later(hass, menu, sent):
    await menu.brain.change(quiet_now())
    await post.send(hass, PHONE, say("Vinduet er åbent", "w"))
    await post.send(hass, PHONE, say(post.CLEAR, "w"))
    await menu.brain.change({"quiet": False})
    assert [c.data["message"] for c in sent] == [post.CLEAR]


async def test_wait_until_home_but_not_on_a_trip(hass, menu, sent, monkeypatch):
    monkeypatch.setattr(post, "phones", lambda _h: {"person.anna": PHONE})
    hass.states.async_set("person.anna", "not_home")
    await menu.brain.change({"home": True})
    await post.send(hass, PHONE, say("Skraldet skal ud"))
    assert sent == []
    hass.states.async_set("person.anna", "home")
    await menu.brain.flush()
    assert len(sent) == 1
    hass.states.async_set("person.anna", "not_home")
    await menu.leave_home(None)
    await post.send(hass, PHONE, say("Der er vand på gulvet"))
    assert len(sent) == 2


async def test_settings_from_outside_are_cleaned():
    assert post.clean({"quiet": "ja", "from": "25:99", "gather": 7}) == post.SETTINGS
    assert post.clean(None) == post.SETTINGS
    assert post.clean({"gather": 15, "to": "06:30"})["to"] == "06:30"


async def test_a_trip_pauses_every_app_and_starts_them_again(hass, menu):
    asked = []

    async def trip(on, back):
        asked.append((on, back))
        return ["Pauset" if on else "I gang"]

    def broken(on, back):
        raise RuntimeError

    mates.join(hass, "aaa", "A", "/a", trip=broken)  # en fejl i én app må ikke stoppe de andre
    mates.join(hass, "bbb", "B", "/b", trip=trip)
    back = dt_util.now().date() + timedelta(days=5)
    assert await menu.leave_home(back.isoformat()) == ["Pauset"]
    assert menu.trip["back"] == back.isoformat() and menu.brain.away
    with pytest.raises(hub.HubError):
        await menu.leave_home(None)
    menu.trip["back"] = dt_util.now().date().isoformat()
    await menu._minute(dt_util.now())  # hjemkomstdagen: af sig selv
    assert menu.trip is None and not menu.brain.away
    assert asked == [(True, back), (False, None)]


async def test_the_trip_ends_after_the_start_so_no_app_is_forgotten(hass, menu):
    asked = []
    mates.join(hass, "aaa", "A", "/a", trip=lambda on, back: asked.append(on))
    await menu.leave_home(None)
    menu.trip["back"] = dt_util.now().date().isoformat()
    hass.set_state(CoreState.starting)
    await menu._minute(dt_util.now())
    assert menu.trip and asked == [True]
    hass.set_state(CoreState.running)
    await menu._minute(dt_util.now())
    assert menu.trip is None and asked == [True, False]


async def test_coming_home_while_the_apps_are_pausing(hass, menu, hass_storage):
    begun, go, asked = asyncio.Event(), asyncio.Event(), []

    async def trip(on, back):
        asked.append(on)
        if on:
            begun.set()
            await go.wait()
        return ["Ja"]

    mates.join(hass, "aaa", "A", "/a", trip=trip)
    leaving = hass.async_create_task(menu.leave_home(None))
    await begun.wait()
    assert hass_storage[hub.KEY]["data"]["trip"]  # gemt, før alle er færdige
    home = hass.async_create_task(menu.home())
    await asyncio.sleep(0)
    go.set()
    assert await leaving == ["Ja"] and await home == ["Ja"]
    assert menu.trip is None and asked == [True, False]


async def test_messages_wait_for_a_phone_that_is_not_here_yet(hass, menu):
    await menu.brain.change(quiet_now())
    await post.send(hass, PHONE, say("Vasken er færdig"))
    await menu.brain.change({"quiet": False})  # efter en genstart kommer telefonen lidt senere
    assert menu.brain.waiting[PHONE]
    sent = async_mock_service(hass, "notify", PHONE)
    await menu.brain.flush()
    assert [c.data["message"] for c in sent] == ["Vasken er færdig"]
    assert not menu.brain.waiting


async def test_one_broken_phone_does_not_stop_the_others(hass, menu):
    async def broken(_call):
        raise TimeoutError

    hass.services.async_register("notify", "a_broken", broken)
    sent = async_mock_service(hass, "notify", PHONE)
    with pytest.raises(HomeAssistantError, match="TimeoutError"):  # den fejl, alle apps kender
        await post.send(hass, "a_broken", say("Vasken er færdig"))
    await menu.brain.change(quiet_now())
    for phone in ("a_broken", PHONE):
        await post.send(hass, phone, say("Vasken er færdig"))
    await menu.brain.change({"quiet": False})
    await menu.brain.flush()
    assert len(sent) == 1 and not menu.brain.waiting


async def test_a_trip_needs_a_day_ahead(hass, menu):
    for wrong in ("2020-01-01", "i morgen"):
        with pytest.raises(hub.HubError):
            await menu.leave_home(wrong)
    assert menu.trip is None


async def test_a_no_with_a_reason_is_not_an_error(hass, menu, caplog):
    def no():
        raise ServiceValidationError("Der er ingen AI")

    def broken():
        raise RuntimeError("i stykker")

    mates.join(hass, "aaa", "A", "/a", no=no, broken=broken)
    assert await mates.call(hass, "aaa", "no") is None and "Traceback" not in caplog.text
    assert await mates.call(hass, "aaa", "broken") is None and "Traceback" in caplog.text


async def test_guests_reach_everyone(hass, menu):
    got = []
    mates.join(hass, "aaa", "A", "/a", party=lambda data: got.append(data) or ["Lys tændt"])
    with pytest.raises(hub.HubError):
        await menu.guests({"adults": 0})
    assert await menu.guests({"adults": 4, "children": "2"}) == ["Lys tændt"]
    assert got == [{"adults": 4, "children": 2, "tidy": True}]


async def test_today_is_sorted_and_setup_hides_what_is_done(hass, menu):
    rows = [
        {"id": "1", "text": "Senere", "level": "info"},
        {"id": "2", "text": "Nu", "level": "now"},
        {"id": "3", "text": ""},
    ]
    found = [
        {"id": "x", "icon": "x", "text": "Brug den", "done": False, "value": "hemmelig"},
        {"id": "y", "icon": "y", "text": "", "done": True},
    ]
    used = []
    mates.join(
        hass, "aaa", "A", "/a", today=lambda: rows, setup=lambda: found, use_setup=used.append
    )
    seen = menu.public(True)
    assert [r["text"] for r in seen["today"]] == ["Nu", "Senere"]
    mine = next(s for s in seen["setup"] if s["app"] == "aaa")
    assert [r["id"] for r in mine["rows"]] == ["x"] and mine["rows"][0]["value"] is None
    assert menu.public(False)["setup"] == []
    await menu.use_setup({"aaa": ["x"], "findes-ikke": ["z"]})
    assert used == [["x"]]


def test_the_answer_from_an_ai_is_cleaned():
    seen = hub.parse(
        'Her er den:\n```json\n{"kind":"bottle","name":" Aperol  70 cl ","shop":5}\n```'
    )
    assert seen["kind"] == "bottle" and seen["name"] == "Aperol 70 cl" and seen["shop"] == ""
    assert hub.parse({"kind": "rocket"})["kind"] == "other"
    for bad in ("", "ved ikke", "{", "[1]"):
        with pytest.raises(hub.HubError):
            hub.parse(bad)


async def test_a_photo_goes_to_the_app_that_can_use_it(hass, menu):
    seen = hub.parse({"kind": "bottle", "name": "Aperol & co"})
    assert menu.goes(seen)[0]["missing"]
    mates.join(hass, "barmate", "BarMate", "/barmate")
    assert menu.goes(seen)[0] == {"kind": "bottle", "app": "barmate", "name": "BarMate"}
    assert (await menu.place(seen, "demo-a"))["url"] == "/barmate?new=Aperol%20%26%20co"
    with pytest.raises(hub.HubError):
        await menu.place({"kind": "parcel"}, "demo-a")  # PostMate er her ikke


async def test_a_receipt_is_handed_over_once(hass, menu):
    got = []

    async def receipt(photo, ending):
        got.append((photo, ending))
        return {"did": "Læser den"}

    mates.join(hass, "menumate", "MenuMate", "", receipt=receipt)
    first = menu._remember_photo("demo-a", JPG, "jpg")
    second = menu._remember_photo("demo-b", b"sample", "png")
    data = {"kind": "food_receipt", "scan_id": first}
    with pytest.raises(hub.HubError, match="expired_scan"):
        await menu.place(data, "demo-b")
    assert not got
    assert await menu.place(data, "demo-a") == {"did": "Læser den"}
    assert got == [(JPG, "jpg")]
    with pytest.raises(hub.HubError, match="expired_scan"):
        await menu.place(data, "demo-a")
    assert second in menu.photos
    await menu._drop_old(dt_util.utcnow() + timedelta(minutes=6))
    assert not menu.photos


async def test_scan_says_why_when_it_can_not(hass, menu):
    with pytest.raises(hub.HubError, match="photo"):
        await menu.scan(b"GIF89a", "demo-a")
    with pytest.raises(hub.HubError, match="no_ai"):
        await menu.scan(JPG, "demo-a")


async def test_a_photo_is_read_by_the_ai_and_the_copy_is_removed(
    hass, hass_ws_client, hass_client, tmp_path, monkeypatch
):
    for name in ("homeassistant", "http", "ai_task"):
        assert await async_setup_component(hass, name, {})
    entry = MockConfigEntry(domain="test")
    entry.add_to_hass(hass)
    menu = await hub.attach(hass, entry)
    asked, trouble, reply = [], [], {"kind": "bottle", "name": "Aperol"}

    async def answer(_hass, **question):
        asked.append(question)
        assert [f.read_bytes() for f in tmp_path.iterdir()] == [JPG]
        if reply is None:
            raise trouble[0]
        return SimpleNamespace(data=json.dumps(reply))

    monkeypatch.setattr("homeassistant.components.ai_task.async_generate_data", answer)
    for name, can in (("blind", 1), ("min", 3), ("anden", 3)):
        hass.states.async_set(f"ai_task.{name}", "unknown", {"supported_features": can})
    mates.join(hass, "barmate", "BarMate", "/barmate")
    ws, client = await hass_ws_client(hass), await hass_client()

    async def do(action, **data):
        await ws.send_json_auto_id({"type": "mates/do", "action": action, "data": data})
        return await ws.receive_json()

    hass.config.media_dirs = {"local": str(tmp_path)}
    assert (await do("ai", ai="ai_task.min"))["success"]
    changed = await client.post(
        "/api/mates/scan", data=JPG, headers={"X-Mate-Provider": "ai_task.demo"}
    )
    assert changed.status == 400 and not asked
    seen = await (await client.post("/api/mates/scan", data=JPG)).json()
    assert seen["kind"] == "bottle" and seen["goes"][0]["app"] == "barmate"
    assert asked[0]["entity_id"] == "ai_task.min" and not list(tmp_path.iterdir())
    assert (await do("place", **seen))["result"]["url"] == "/barmate?new=Aperol"
    await do("ai", ai="ai_task.blind")  # den kan ikke se billeder, så en anden bliver spurgt
    await menu.scan(JPG, "demo-a")
    assert asked[1]["entity_id"] == "ai_task.anden"
    reply = None
    # En langsom AI giver TimeoutError, som Python regner for en fejl på disken
    for error in (HomeAssistantError("AI'en sover"), TimeoutError(), RuntimeError("av")):
        trouble[:] = [error]
        failed = await client.post("/api/mates/scan", data=JPG)
        assert failed.status == 400 and (await failed.json())["message"] == "ai"
        assert not list(tmp_path.iterdir())
    big = await client.post("/api/mates/scan", data=b"\xff\xd8\xff" + b"x" * hub.MAX_PHOTO)
    assert big.status == 413
    hass.config.media_dirs = {}
    assert (await (await client.post("/api/mates/scan", data=JPG)).json())["message"] == "media"
    for unload in entry._on_unload or []:
        unload()


async def test_menumate_makes_the_food_for_the_guests(hass, menu):
    got, slow = [], asyncio.Event()

    async def guests(want):
        got.append(want)
        await slow.wait()
        return True

    mates.join(hass, "menumate", "MenuMate", "", guests=guests)
    before = asyncio.wait
    with patch.object(hub.asyncio, "wait", lambda jobs, timeout: before(jobs, timeout=0.05)):
        assert await menu.guests({"adults": 2}) == ["MenuMate is making the menu"]  # venter ikke
        assert got == [{"adults": 2, "children": 0}]
        slow.set()
        await hass.async_block_till_done()

        async def no(want):
            raise ServiceValidationError("Der er ingen AI")

        mates.join(hass, "menumate", "MenuMate", "", guests=no)
        with pytest.raises(hub.HubError, match="guests"):
            await menu.guests({"adults": 2})


# ---- én backup af det hele ----

A, B, OLD = "barmate", "fixmate", "wattmate"


def with_copies(hass, app, data):
    """En app, der kan være med i backuppen. data er det, den har i sig."""

    async def backup():
        return await copies.save(hass, app, 1, dict(data))

    async def look(path):
        return f"{len(await copies.load(hass, path, app, 1))} ting"

    async def use(path):
        new = await copies.load(hass, path, app, 1)
        data.clear()
        data.update(new)
        return True

    offers = {"backup": backup, "look_backup": look, "use_backup": use}
    return mates.join(hass, app, hub.NAMES[app], f"/{app}", **offers)


async def upload(hass, menu, source):
    """Som når filen kommer fra skærmen: i sin egen mappe, som menuen selv rydder op i."""
    folder = Path(await hass.async_add_executor_job(tempfile.mkdtemp, "", "mates-"))
    target = folder / "all.zip"
    await hass.async_add_executor_job(shutil.copy, source, target)
    return target, await menu.look(target)


async def test_one_backup_of_every_app(hass, menu):
    bar, fix = {"gin": 1}, {"ovn": 1, "emhætte": 2}
    with_copies(hass, A, bar)
    with_copies(hass, B, fix)
    mates.join(hass, OLD, "WattMate", "/wattmate")  # er ikke opdateret endnu
    await menu.brain.change({"gather": 15})
    menu.ai = "ai_task.min"
    assert await menu.backup() == {"apps": ["BarMate", "FixMate"], "without": ["WattMate"]}
    saved = menu.made[0]
    bar["rom"], fix["støvsuger"] = 1, 3
    await menu.brain.change({"gather": 0})
    menu.ai = ""

    path, seen = await upload(hass, menu, saved)
    assert [(r["app"], r["text"], r["state"]) for r in seen["apps"]] == [
        (A, "1 ting", "ok"),
        (B, "2 ting", "ok"),
    ]
    assert seen["settings"] and len(bar) == 2  # intet er ændret, før man vælger
    with pytest.raises(hub.HubError, match="none"):
        await menu.restore([], False, seen["preview"])
    did = await menu.restore([A, OLD], False, seen["preview"])
    assert len(did) == 1 and "BarMate" in did[0]
    assert bar == {"gin": 1} and len(fix) == 3 and menu.brain.settings["gather"] == 0
    assert menu.box is None and not path.parent.exists()
    with pytest.raises(hub.HubError, match="again"):
        await menu.restore([B], False, seen["preview"])

    _, second = await upload(hass, menu, saved)
    assert len(await menu.restore([A, B], True, second["preview"])) == 3
    assert len(fix) == 2 and menu.brain.settings["gather"] == 15 and menu.ai == "ai_task.min"


async def test_a_backup_that_would_miss_something_is_not_made(hass, menu, caplog):
    with_copies(hass, A, {"gin": 1})

    async def full():
        raise OSError("no space")

    mates.join(hass, B, "FixMate", "/fixmate", backup=full)
    with pytest.raises(hub.HubError, match="make"):
        await menu.backup()
    assert menu.made is None and "fixmate" in caplog.text


async def test_an_app_that_can_not_read_its_part_is_left_alone(hass, menu, caplog):
    bar = {"gin": 1}
    leave = with_copies(hass, A, bar)
    with_copies(hass, B, {"ovn": 1})
    await menu.backup()
    leave()

    async def no(path):
        raise copies.CopyError("newer")

    mates.join(hass, A, "BarMate", "/barmate", look_backup=no, use_backup=no)
    _, seen = await upload(hass, menu, menu.made[0])
    assert [r["state"] for r in seen["apps"]] == ["bad", "ok"]
    did = await menu.restore([A, B], False, seen["preview"])
    assert "kunne ikke" in did[0] or "couldn't" in did[0]
    assert "FixMate" in did[1]


async def test_a_file_that_is_not_a_backup(hass, menu, tmp_path):
    def zipped(name, **files):
        with zipfile.ZipFile(tmp_path / name, "w") as box:
            for file, text in files.items():
                box.writestr(file.replace("_", "."), text)
        return tmp_path / name

    head = {"app": "mates", "version": 1, "made": "2026-12-29T12:00:00+01:00"}
    text = tmp_path / "tekst.zip"
    text.write_text("hej")
    (tmp_path / "tom.zip").write_bytes(b"")
    half = zipped("hel.zip", mates_json=json.dumps(head), barmate_json="{}" * 500)
    (tmp_path / "halv.zip").write_bytes(half.read_bytes()[:200])
    for file, why in (
        (text, "backup"),
        (tmp_path / "tom.zip", "backup"),
        (tmp_path / "halv.zip", "backup"),
        (zipped("a.zip", noget_json="{}"), "backup"),
        (zipped("b.zip", mates_json="[]"), "backup"),
        (zipped("c.zip", mates_json=json.dumps({**head, "made": 5})), "backup"),
        (zipped("d.zip", mates_json=json.dumps({**head, "app": "andet"})), "backup"),
        (zipped("e.zip", mates_json=json.dumps({**head, "version": 2})), "newer"),
    ):
        with pytest.raises(hub.HubError, match=why):
            await upload(hass, menu, file)
        assert menu.box is None
    # En app fra en nyere udgave, og en, der ikke er her, vælter ikke resten
    odd = zipped("f.zip", mates_json=json.dumps(head), barmate_json="{}", ukendt_json="{}")
    _, seen = await upload(hass, menu, odd)
    assert [(r["app"], r["state"]) for r in seen["apps"]] == [(A, "missing")]


async def test_files_in_a_backup_stay_where_they_belong(hass, tmp_path):
    first, folder = tmp_path / "a.jpg", tmp_path / "ny"
    first.write_bytes(JPG)
    path = await copies.save(hass, A, 1, {}, {"a.jpg": first, "væk.jpg": tmp_path / "findes ikke"})
    wanted = {name: folder / name for name in ("a.jpg", "væk.jpg")}
    good = lambda raw: raw.startswith(b"\xff\xd8")  # noqa: E731
    assert await copies.unpack(hass, path, wanted, 5, good) == set()  # for stor
    assert await copies.unpack(hass, path, wanted, 99, lambda raw: False) == set()
    assert await copies.unpack(hass, path, wanted, 99, good) == {"a.jpg"}
    assert (folder / "a.jpg").read_bytes() == JPG
    assert await copies.unpack(hass, path, wanted, 99, good) == set()  # den er der allerede

    def full(raw):
        raise OSError("no space")

    (folder / "a.jpg").unlink()
    with pytest.raises(copies.CopyError, match="disk"):
        await copies.unpack(hass, path, wanted, 99, full)
    assert not list(folder.iterdir())
    copies.clean(path.parent)


async def test_an_old_backup_is_cleaned_up(hass, menu):
    with_copies(hass, A, {"gin": 1})
    await menu.backup()
    made = menu.made[0]
    await upload(hass, menu, made)
    seen = menu.box[0].folder
    await menu._drop_old(dt_util.utcnow())
    assert made.exists() and seen.exists()
    await menu._drop_old(dt_util.utcnow() + hub.KEEP)
    assert not made.parent.exists() and not seen.exists() and menu.made is menu.box is None


async def test_a_backup_left_by_a_restart_is_cleaned_up(hass, menu, tmp_path, monkeypatch):
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    old, new, other = (tmp_path / n for n in ("mates-old", "mates-new", "andet"))
    for folder in (old, new, other):
        folder.mkdir()
        (folder / "backup.zip").write_bytes(b"x")
    for folder in (old, other):
        os.utime(folder, (1, 1))
    await menu._minute(dt_util.now().replace(minute=5))
    assert old.exists()
    await menu._minute(dt_util.now().replace(minute=0))
    assert not old.exists() and new.exists() and other.exists()


async def test_the_backup_over_http(hass, hass_client, hass_ws_client, hass_admin_user):
    assert await async_setup_component(hass, "http", {})
    entry = MockConfigEntry(domain="test")
    entry.add_to_hass(hass)
    menu = await hub.attach(hass, entry)
    bar = {"gin": 1}
    with_copies(hass, A, bar)
    ws, web = await hass_ws_client(hass), await hass_client()
    url = "/api/mates/backup"

    async def do(n, action, **data):
        await ws.send_json({"id": n, "type": "mates/do", "action": action, "data": data})
        return await ws.receive_json()

    assert (await web.get(url)).status == 404
    assert (await do(1, "backup"))["result"]["apps"] == ["BarMate"]
    answer = await web.get(url)
    file = await answer.read()
    assert answer.status == 200 and file[:2] == b"PK"
    assert "mate-backup-" in answer.headers["Content-Disposition"]
    bar.clear()
    assert (await web.post(url, data=b"hej")).status == 400
    seen = await (await web.post(url, data=file)).json()
    assert seen["apps"][0]["text"] == "1 ting"
    assert not (await do(2, "restore", apps=5))["success"]
    other = await (await web.post(url, data=file)).json()
    assert other["preview"] != seen["preview"]
    for number, token in enumerate(["", seen["preview"]], 10):
        reply = await do(number, "restore", apps=[A], preview=token)
        assert reply["error"]["code"] == "again"
        assert not bar
    assert (await do(13, "restore", apps=[A], preview=other["preview"]))["result"][
        "did"
    ] and bar == {"gin": 1}
    assert (await do(14, "restore", apps=[A], preview=other["preview"]))["error"]["code"] == "again"
    hass_admin_user.groups = []
    assert (await web.get(url)).status == (await web.post(url, data=file)).status == 401
    for unload in entry._on_unload or []:
        unload()
    await hass.async_block_till_done()
    assert menu.made is None


async def test_a_file_from_before_1980_does_not_stop_the_backup(hass, tmp_path):
    old = tmp_path / "billede.jpg"
    old.write_bytes(JPG)
    os.utime(old, (0, 0))
    made = await copies.save(hass, "fixmate", 1, {}, {"billede.jpg": old})
    os.utime(made, (0, 0))
    whole = await copies.pack(hass, {"fixmate": made}, {})
    with zipfile.ZipFile(whole) as box:
        assert "fixmate.zip" in box.namelist()
    for path in (made, whole):
        copies.clean(path.parent)


async def test_search_in_all_apps(hass, menu):
    rows = [
        {"icon": "📦", "text": "Pakke fra GLS", "note": "I dag", "words": "GLS-123", "url": "/a"},
        {"icon": "🧾", "text": "GLS kvittering", "secret": "x"},
        {"text": ""},
    ]
    mates.join(hass, "aaa", "Appen", "/a", find=lambda: rows)
    mates.join(hass, "bbb", "B", "/b", find=lambda: 1 / 0)  # må ikke vælte de andre
    found = menu.find("gls")
    assert [r["text"] for r in found] == ["GLS kvittering", "Pakke fra GLS"]
    assert found[1]["app"] == "Appen" and found[1]["url"] == "/a"
    assert "secret" not in found[0] and "words" not in found[1]
    assert [r["text"] for r in menu.find("  I DAG  gls-1 ")] == ["Pakke fra GLS"]
    for nothing in ("", "   ", None, "gls findesikke"):
        assert menu.find(nothing) == []
    assert menu.public(True)["can_find"]


async def test_the_week_is_sent_once_and_only_to_the_chosen(hass, menu, sent, monkeypatch):
    monkeypatch.setattr(post, "phones", lambda _h: {"person.anna": PHONE})
    today = dt_util.now().date()
    days = [(today + timedelta(days=n)).isoformat() for n in (-3, 0, 2)]
    rows = [
        {"icon": "🗑️", "text": "Rest", "day": days[2]},
        {"icon": "☑️", "text": "Gammel", "day": days[0]},
        {"icon": "🍝", "text": "Lasagne", "day": days[1], "time": "18:00"},
        {"text": "Uden dag"},
        {"text": "Forkert", "day": "i morgen"},
    ]
    mates.join(hass, "aaa", "A", "/a", week=lambda: rows)
    assert [r["text"] for r in menu.coming()] == ["Gammel", "Lasagne", "Rest"]
    await menu.tell_week(today)
    assert sent == []  # ingen har bedt om den
    await menu.set_week({"phones": [PHONE, "ukendt"], "day": 6, "hour": 18})
    assert menu.week["phones"] == [PHONE]
    await menu.tell_week(today)
    await menu.tell_week(today)
    assert len(sent) == 1
    lines = sent[0].data["message"].split("\n")
    assert len(lines) == 2 and "Gammel" in lines[0] and "🍝 18:00 Lasagne" in lines[0]
    for bad in ({"day": 7}, {"hour": 24}, {"hour": "x"}):
        with pytest.raises(ValueError):
            await menu.set_week({"phones": [], **bad})
    assert menu.public(False)["week_to"] is None and menu.public(False)["phones"] == []


async def test_weekly_backup_is_checked_and_the_latest_four_are_kept(
    hass, menu, tmp_path, monkeypatch
):
    monkeypatch.setattr(hass.config, "config_dir", str(tmp_path))
    menu.kept = []  # en anden test kan have lagt en i den fælles mappe
    good = [True]

    async def make():
        return await copies.save(hass, "aaa", 1, {"n": 1})

    async def look(path):
        if not good[0]:
            raise copies.CopyError("backup")
        return "1 ting"

    monkeypatch.setitem(hub.NAMES, "aaa", "A")
    mates.join(hass, "aaa", "A", "/a", backup=make, look_backup=look)
    folder = tmp_path / copies.KEPT
    folder.mkdir()
    mine = folder / "min-egen.zip"
    mine.write_bytes(b"x")
    for n in range(1, 6):
        (folder / f"mate-backup-2025-01-0{n}.zip").write_bytes(b"x")
    assert menu._due(dt_util.now().date())
    await menu.weekly()
    assert menu.bad == "" and len(menu.kept) == copies.MOST and mine.exists()
    assert menu.kept[0]["day"] == dt_util.now().date().isoformat()
    assert not menu._due(dt_util.now().date())
    assert menu._due(dt_util.now().date() + timedelta(days=7))
    # Prøv den: den bliver læst, og intet er ændret
    seen = await menu.use_kept(menu.kept[0]["name"])
    assert seen["apps"][0]["state"] == "ok"
    before = sorted(f.name for f in folder.iterdir())
    with pytest.raises(hub.HubError, match="backup"):
        await menu.use_kept(menu.kept[-1]["name"])  # den er i stykker
    for wrong in ("../../secrets.yaml", "min-egen.zip", "mate-backup-1999-01-01.zip"):
        with pytest.raises(hub.HubError, match="again"):
            await menu.use_kept(wrong)
    # En, der ikke kan læses, tæller ikke og skubber ingen ud
    good[0] = False
    await menu.weekly()
    assert menu.bad == "backup" and menu.public(True)["auto_bad"] == "backup"
    assert sorted(f.name for f in folder.iterdir()) == before
    monkeypatch.setattr(copies, "ROOM", 10**18)
    good[0] = True
    await menu.weekly()
    assert menu.bad == "disk"


async def test_undo_goes_to_the_right_app(hass, menu):
    mates.join(hass, "aaa", "A", "/a", undo=lambda key: key == "rigtig")
    assert await hub._act(menu, "undo", {"app": "aaa", "key": "rigtig"}, None) is None
    for app, key in (("aaa", "forkert"), ("zzz", "rigtig")):
        with pytest.raises(hub.HubError, match="undo"):
            await hub._act(menu, "undo", {"app": app, "key": key}, None)


def test_the_page_hears_it_when_someone_else_ends_its_subscription():
    """Numrene begynder forfra efter en genstart, så et gammelt nummer kan ramme vores."""
    told, left = [], []
    line = SimpleNamespace(subscriptions={}, send_message=told.append)
    mates.watch(line, 7, lambda: left.append(1), lambda: left.append(2))
    line.subscriptions.pop(7)()  # sådan melder Home Assistant fra
    assert left == [1, 2]
    assert [m["id"] for m in told] == [7] and told[0]["event"] is None
    mates.watch(line, 8, lambda: left.append(3))
    line.subscriptions[8]()  # og sådan, når forbindelsen lukker
    assert left == [1, 2, 3] and len(told) == 1


async def test_an_app_with_its_own_administrators(hass, menu):
    """Er man ikke en af dem, kan man heller ikke ændre den fra menuen."""
    picked, bar = [], {"gin": 1}
    with_copies(hass, A, bar)
    offers = {"use_setup": picked.append, "boss": lambda user: user == "ejer"}
    mates.join(hass, "postmate", "PostMate", "/postmate", **offers)
    want = {"picked": {"postmate": ["phones"]}}
    with pytest.raises(hub.HubError, match="admin"):
        await hub._act(menu, "setup", want, "gæst")
    await hub._act(menu, "setup", want, "ejer")
    with pytest.raises(hub.HubError, match="failed"):  # en liste i stedet for app -> valg
        await hub._act(menu, "setup", {"picked": [100, "aaa"]}, "ejer")
    assert picked == [["phones"]]
    await menu.backup()
    _, seen = await upload(hass, menu, menu.made[0])
    with pytest.raises(hub.HubError, match="admin"):
        await hub._act(menu, "restore", {"apps": ["postmate"]}, "gæst")
    did = (
        await hub._act(
            menu, "restore", {"apps": [A, "postmate"], "preview": seen["preview"]}, "gæst"
        )
    )["did"]
    assert len(did) == 2 and "PostMate" in did[1]


async def test_hub_access_is_minimal_and_persistent(hass, menu, monkeypatch):
    await hass.auth.async_create_user("Demo Owner")
    user = await hass.auth.async_create_user("Demo A")
    admin = SimpleNamespace(is_admin=True)
    monkeypatch.setattr(
        menu,
        "today",
        lambda: [{"text": "Demo B", "level": "today"}, {"text": "Demo C", "level": "info"}],
    )
    assert menu.access_for(user) == "normal"
    key = menu._remember_photo(user.id, JPG, "jpg")
    await menu.set_access({"id": user.id, "mode": "count"})
    assert key not in menu.photos
    limited = menu.for_user(user)
    assert limited["count"] == 1 and not limited["today"]
    assert "Demo" not in str(limited) and "apps" not in limited
    assert menu.access_for(admin) == "normal"
    again = hub.Hub(hass)
    await again.load()
    assert again.access_for(user) == "count"
    await menu.set_access({"id": user.id, "mode": "guest", "hours": 1})
    assert menu.access_for(user) == "count"
    assert any(row["id"] == user.id and row["mode"] == "guest" for row in await menu.accounts())
    menu.access[user.id]["until"] = 1
    assert menu.access_for(user) == "blocked" and menu.for_user(user)["count"] == 0
    await menu.set_access({"id": user.id, "mode": "normal"})
    assert menu.access_for(user) == "normal"
    for hours in (0, True, 9, "8"):
        with pytest.raises(hub.HubError):
            await menu.set_access({"id": user.id, "mode": "guest", "hours": hours})


async def test_hub_permissions_cover_websocket_and_scan(
    hass, hass_ws_client, hass_client, hass_admin_user
):
    assert await async_setup_component(hass, "http", {})
    entry = MockConfigEntry(domain="test")
    entry.add_to_hass(hass)
    menu = await hub.attach(hass, entry)
    ws, web = await hass_ws_client(hass), await hass_client()
    try:
        await ws.send_json_auto_id({"type": "mates/do", "action": "accounts"})
        assert (await ws.receive_json())["success"]
        with pytest.raises(hub.HubError, match="admin"):
            await menu.set_access({"id": hass_admin_user.id, "mode": "blocked"})
        hass_admin_user.groups = []
        hass_admin_user.invalidate_cache()
        step = f"{dt_util.now().date()}/away/fixmate"
        await ws.send_json_auto_id(
            {"type": "mates/do", "action": "plan", "data": {"step": step, "checked": True}}
        )
        assert (await ws.receive_json())["result"] == {"steps": [step]}
        await ws.send_json_auto_id({"type": "mates/do", "action": "plan"})
        assert (await ws.receive_json())["result"] == {"steps": [step]}
        await ws.send_json_auto_id({"type": "mates/plan_watch"})
        assert (await ws.receive_json())["success"]
        assert (await ws.receive_json())["event"] == {"steps": [step]}
        other = await hass.auth.async_create_user("Demo B")
        await menu.plan(other, {"add": [step]})
        await menu.plan(hass_admin_user, {"step": step, "checked": False})
        assert (await ws.receive_json())["event"] == {"steps": []}
        await menu.set_access({"id": hass_admin_user.id, "mode": "blocked"})
        assert (await ws.receive_json())["event"] == {"restricted": True}
        await ws.send_json_auto_id({"type": "mates/plan_watch"})
        assert (await ws.receive_json())["error"]["code"] == "restricted"
        await ws.send_json_auto_id({"type": "mates/hub"})
        assert (await ws.receive_json())["result"]["access"] == "blocked"
        for action in hub.ACTIONS:
            await ws.send_json_auto_id({"type": "mates/do", "action": action})
            assert (await ws.receive_json())["error"]["code"] in ("admin", "restricted")
        assert (await web.post("/api/mates/scan", data=JPG)).status == 403
    finally:
        for unload in entry._on_unload or []:
            unload()


async def test_personal_plan_steps(hass, menu, freezer):
    freezer.move_to(dt_util.now().replace(hour=12))
    user = await hass.auth.async_create_user("Demo A")
    other = await hass.auth.async_create_user("Demo B")
    today = dt_util.now().date()
    a, b = f"{today}/away/fixmate", f"{today}/evening/postmate"
    assert menu.for_user(user)["plan_sync"]
    await asyncio.gather(
        menu.plan(user, {"step": a, "checked": True}),
        menu.plan(user, {"step": b, "checked": True}),
    )
    assert await menu.plan(user, {}) == [a, b]
    assert await menu.plan(other, {}) == []
    assert await menu.plan(user, {"add": [a, a]}) == [a, b]
    again = hub.Hub(hass)
    await again.load()
    assert await again.plan(user, {}) == [a, b]
    assert await menu.plan(user, {"step": a, "checked": False}) == [b]
    for bad in [
        {"add": [a, "invalid"]},
        {"step": b, "checked": 0},
        {"add": [a], "user": other.id},
        {"add": [f"{today + timedelta(days=7)}/away/fixmate"]},
        {"add": [f"{today}/away/other"]},
    ]:
        with pytest.raises(hub.HubError):
            await menu.plan(user, bad)
    with (
        patch.object(menu._plan_store, "async_save", side_effect=OSError),
        pytest.raises(hub.HubError),
    ):
        await menu.plan(user, {"add": [a]})
    assert await menu.plan(user, {}) == [b]
    await menu.set_access({"id": other.id, "mode": "count"})
    assert "plan_sync" not in menu.for_user(other)
    with pytest.raises(hub.HubError):
        await menu.plan(other, {"add": [a]})
    menu._plans[user.id].append(f"{today - timedelta(days=1)}/away/fixmate")
    assert await menu.plan(user, {}) == [b]
    assert menu._plans[user.id] == [b]


async def test_personal_snapshots(hass, menu):
    user = await hass.auth.async_create_user("Demo A")
    other = await hass.auth.async_create_user("Demo B")
    data = {"key": "fix.stock", "revision": 0, "rows": ["Demo"]}
    assert (await menu.personal(user, data))["revision"] == 1
    with pytest.raises(hub.HubError, match="changed"):
        await menu.personal(user, data)
    with pytest.raises(hub.HubError):
        await menu.personal(user, {**data, "revision": 1, "rows": [{}]})
    again = hub.Hub(hass)
    await again.load()
    assert (await again.personal(user, {"key": "fix.stock"}))["rows"] == ["Demo"]
    assert (await again.personal(other, {"key": "fix.stock"}))["rows"] == []
    again.access[other.id] = {"mode": "count"}
    with pytest.raises(hub.HubError):
        await again.personal(other, data)


async def test_together(hass, menu):
    user = await hass.auth.async_create_user("Demo A")
    assert menu.for_user(user)["connect_tools"]
    meal = {"day": "2027-01-01", "dish": "Demo", "minutes": 30}
    mates.join(hass, "menumate", "MenuMate", "", dinner=lambda: [meal, {**meal, "done": True}])
    mates.join(hass, "barmate", "BarMate", "", pairing=lambda dish: [dish + " zero"])
    mates.join(
        hass, "postmate", "PostMate", "", brief=lambda uid: ["Demo"] if uid == user.id else []
    )
    result = await menu.connections(user)
    assert result["menu"] == [{**meal, "drinks": ["Demo zero"]}]
    assert result["mine"] == ["Demo"]
    request = {"minutes": 30, "kwh": 2, "within": 60}
    assert await menu.energy_window(request) == {}
    now = dt_util.utcnow()
    mates.join(
        hass,
        "wattmate",
        "WattMate",
        "",
        best=lambda data: {
            "start": now,
            "end": data["before"],
            "cost": data["kwh"] * data["hours"],
        },
    )
    assert (await menu.energy_window(request))["cost"] == 1
    with pytest.raises(hub.HubError):
        await menu.energy_window({**request, "within": 29})


async def test_restore_safety_copy(hass, menu, tmp_path, monkeypatch):
    monkeypatch.setattr(hass.config, "config_dir", str(tmp_path))
    current = {"demo": 1}
    with_copies(hass, A, current)
    await menu.backup()
    _, seen = await upload(hass, menu, menu.made[0])
    current["demo"] = 2
    with (
        patch.object(copies, "keep", side_effect=copies.CopyError("disk")),
        pytest.raises(hub.HubError, match="disk"),
    ):
        await menu.restore([A], False, seen["preview"])
    assert current == {"demo": 2}
    await menu.restore([A], False, seen["preview"])
    assert current == {"demo": 1}
    assert menu._due(dt_util.now().date())
    await menu.weekly()
    assert len(menu.kept) == 2
    before = await menu.use_kept(copies.BEFORE)
    await menu.restore([A], False, before["preview"])
    assert current == {"demo": 2}


async def test_large_personal_list_and_concurrent_writes(hass, menu):
    user = await hass.auth.async_create_user("Demo")
    data = {"key": "print.models", "revision": 0, "rows": [f"Demo {i}" for i in range(300)]}
    answers = await asyncio.gather(
        *(menu.personal(user, data) for _ in range(30)), return_exceptions=True
    )
    assert sum(isinstance(answer, hub.HubError) for answer in answers) == 29
    with pytest.raises(hub.HubError):
        await menu.personal(user, {**data, "revision": 1, "rows": [*data["rows"], "extra"]})
    assert (await menu.personal(user, {"key": "print.models"}))["rows"] == data["rows"]
