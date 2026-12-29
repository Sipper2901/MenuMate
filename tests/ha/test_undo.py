"""Fortryd en sletning. Filen er ens i de apps, der har den."""

from __future__ import annotations

import asyncio
import importlib
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace

import pytest

HERE = Path(__file__).resolve()
ROOT = next(p for p in HERE.parents if (p / "custom_components").is_dir())
APP = next((ROOT / "custom_components").glob("*/undo.py")).parent.name
undo = importlib.import_module(f"custom_components.{APP}.undo")


def book():
    return SimpleNamespace(
        things={"a": {"n": 1, "files": ["x"]}, "b": {"n": 2, "files": []}, "c": {"n": 3}},
        rows=[{"id": "1", "t": "en"}, {"id": "2", "t": "to"}, {"id": "3", "t": "tre"}],
        queue=["a", "b", "c"],
    )


def ready(data):
    return undo.Undo(lambda: data, ("things", "rows", "queue"))


async def test_the_deleted_comes_back_in_its_old_place():
    data = book()
    before, mine = deepcopy(vars(data)), ready(data)

    async def drop():
        del data.things["b"]
        data.things["a"]["files"] = []
        data.rows = [r for r in data.rows if r["id"] != "2"]
        data.queue = ["a", "c"]
        return {"ok": 1}

    answer = await mine.run(drop())
    assert answer["ok"] == 1 and data.queue == ["a", "c"]
    assert mine.use(answer["undo"])
    assert vars(data) == before and list(data.things) == ["a", "b", "c"]
    assert not mine.use(answer["undo"])  # kun én gang


async def test_what_others_changed_is_left_alone():
    data = book()
    mine = ready(data)

    async def drop():
        del data.things["b"]
        data.rows.pop(0)
        data.queue.remove("b")
        mine.seal()  # appens changed()
        data.things["d"] = {"n": 4}  # en anden skriver, mens der bliver gemt

    key = (await mine.run(drop()))["undo"]
    data.things["a"]["n"] = 9
    data.queue.append("d")
    data.rows.append({"id": "4", "t": "fire"})
    assert mine.use(key)
    assert data.things["d"] == {"n": 4} and data.things["a"]["n"] == 9 and data.things["b"]
    assert [r["id"] for r in data.rows] == ["1", "2", "3", "4"]
    assert data.queue == ["a", "c", "d"]


async def test_nothing_to_undo_and_wrong_keys(monkeypatch):
    data = book()
    mine = ready(data)

    async def nothing():
        return None

    async def fail():
        del data.things["a"]
        raise ValueError

    assert await mine.run(nothing()) is None
    with pytest.raises(ValueError):
        await mine.run(fail())
    assert not mine.rows and mine._before is None
    for wrong in (None, "", "x", 5, [], {}):
        assert not mine.use(wrong)

    async def drop():
        data.things.pop("b", None)

    key = (await mine.run(drop()))["undo"]
    now = undo.time.monotonic()
    monkeypatch.setattr(undo.time, "monotonic", lambda: now + undo.KEEP + 1)
    assert not mine.use(key) and "b" not in data.things


async def test_all_or_nothing_and_a_shorter_time(monkeypatch):
    data = book()
    mine = ready(data)

    async def drop():
        del data.things["b"]
        data.things["a"]["n"] = 5

    key = (await mine.run(drop(), 120, True))["undo"]
    data.things["a"]["n"] = 6
    assert not mine.use(key) and "b" not in data.things
    data.things["b"] = {}
    key = (await mine.run(drop(), 120, True))["undo"]
    now = undo.time.monotonic()
    monkeypatch.setattr(undo.time, "monotonic", lambda: now + 121)
    assert not mine.use(key)


async def test_only_the_latest_are_kept():
    data = SimpleNamespace(things={str(i): i for i in range(30)}, rows=[], queue=[])
    mine = ready(data)
    for i in range(30):

        async def drop(i=i):
            del data.things[str(i)]

        await mine.run(drop())
    assert len(mine.rows) == undo.MOST


async def test_two_at_the_same_time_get_their_own_key():
    data = book()
    mine = ready(data)

    async def drop(name):
        del data.things[name]
        mine.seal()
        await asyncio.sleep(0)  # der bliver gemt

    one, two = await asyncio.gather(mine.run(drop("a")), mine.run(drop("b")))
    assert mine.use(two["undo"]) and [*data.things] == ["b", "c"]
    assert mine.use(one["undo"]) and [*data.things] == ["a", "b", "c"]
