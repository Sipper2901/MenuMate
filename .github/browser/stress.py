"""Stresstest i et rigtigt Home Assistant, uden browser. Filen er ens i alle Mate-apps.

Appen får rigtige data fra data.json og derefter tusindvis af opkald med forkerte, enorme og skæve
værdier, først ét ad gangen og så op til 200 på samme tid. Bagefter bliver der lavet en samlet backup,
som bliver hentet ind igen, Home Assistant bliver genstartet, og strømmen går tre gange, mens der
bliver gemt. Den fejler, hvis appen giver et fejlspor i loggen, hænger, glemmer noget eller ødelægger
sin fil. At appen siger nej til forkerte data, er ikke en fejl.

Halvdelen af opkaldene er rigtige: right.json har dem, appen skal sige ja til, og de peger på det, der
er i appen lige nu. Så bliver det også prøvet, når mange retter og sletter det samme på én gang, og
disken er langsom. I teksterne er "$tasks" en af opgaverne, "$parts^" den ting, reservedelen hører
til, "$day" en dag tæt på, "$n" et tal og "$[a|b]" et af ordene. "first" bliver kaldt én gang.

    python .github/browser/stress.py [sekunder] [frø]

Uden et frø er det nyt hver gang. Det bliver skrevet ud, så en fejl kan prøves igen.
"""

# ruff: noqa: E501
from __future__ import annotations

import asyncio
import json
import os
import random
import re
import sys
import tempfile
import time
from collections import Counter, defaultdict, deque
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run import APP, BASE, CONFIG, PORT, ROOT, House, Server, answers, traces

CODE = ROOT / "custom_components" / APP
SKIP = {"restore", "clear", "import", "reset_memory"}  # nulstiller alt, så der intet er at prøve på
SUBSCRIBE = "roommate/homes/subscribe" if APP == "roommate" else f"{APP}/subscribe"
WAIT = 60  # sekunder, før et opkald hænger
HUB = {"place": ("place",), "post": ("quiet", "gather", "home"), "ai": ("ai",), "setup": ("picked",),
       "night": (), "guests": ("on",), "trip": ("on", "back"),
       "find": ("text",), "undo": ("app", "key"), "week": ("phones", "day", "hour"), "auto": ("on",),
       "try": ("name",), "health": (), "alarm": ("phones",)}  # fmt: skip
# Felter, der peger på noget, som findes
POINTS = {"id", "task", "thing", "home", "recipe", "machine", "spool", "printer", "parcel", "note", "log",
          "drink", "bottle", "program", "dish", "item", "name", "key", "person", "who", "by"}  # fmt: skip
BAD: list[Any] = [
    None, True, False, 0, -1, 1, 3.7, 1e308, -1e308, 10**30, "", " ", "a", "æøå 🍺", "x" * 5000,
    "<img src=x onerror=1>", "\x00\n\t", "2026-12-29", "2026-02-31", "9999-12-31", "0001-01-01", "12:30",
    "25:99", "2026-12-29T10:00:00+01:00", "sensor.x", "light.a", "nan", "inf", "1,5", "-0", [], {},
    [None], [[]], {"a": None}, ["a", 1, None], "../../x", "person.test", "todo.x",
]  # fmt: skip


class Luck:
    """Tilfældige værdier, helst nogle, appen kender: dens egne ord og de id'er, der findes nu."""

    def __init__(self, seed: int) -> None:
        self.random = random.Random(seed)
        code = "\n".join(p.read_text(encoding="utf-8") for p in sorted(CODE.glob("*.py")))
        self.keys = sorted(set(re.findall(r'(?:\.get\(|\[)"([a-z_]{1,20})"', code)))
        self.words = sorted(set(re.findall(r'"([a-z_]{2,16})"', code)))
        self.ids = ["findes_ikke"]
        self.live: deque[str] = deque(maxlen=150)
        self.shelves: dict[str, list[tuple[str, str]]] = {}  # tasks -> (id, det, den hører til)

    def value(self, depth: int = 0) -> Any:
        rnd, x = self.random, self.random.random()
        if x < 0.3:
            return rnd.choice(self.ids)
        if x < 0.45:
            return rnd.choice(self.words)
        if x < 0.55:
            return rnd.choice([1, 2, 5, 10, 0.5, 100, "3", "1.5", 2026])
        if depth < 3 and x < 0.68:
            return [self.value(depth + 1) for _ in range(rnd.randint(0, 4))]
        return self.table(depth + 1) if depth < 3 and x < 0.8 else rnd.choice(BAD)

    def table(self, depth: int = 0) -> dict[str, Any]:
        keys = [self.random.choice(self.keys) for _ in range(self.random.randint(0, 9))]
        return {k: self.field(k, depth + 1) for k in keys}

    def field(self, key: str, depth: int = 0) -> Any:
        if self.live and key in POINTS and self.random.random() < 0.7:
            return self.random.choice(self.live)
        return self.table(depth) if depth < 3 and self.random.random() < 0.45 else self.value(depth)

    def twist(self, old: Any) -> Any:
        """Noget rigtigt, hvor lidt af det er blevet forkert."""
        rnd = self.random
        if isinstance(old, dict):
            new = {
                k: self.twist(v) if rnd.random() < 0.5 else v
                for k, v in old.items()
                if rnd.random() > 0.08
            }
            if rnd.random() < 0.3:
                new[rnd.choice(self.keys)] = self.value()
            return new
        if isinstance(old, list):
            return (
                [self.twist(v) for v in old] * rnd.choice([1, 1, 1, 2])
                if rnd.random() < 0.8
                else self.value()
            )
        return self.value() if rnd.random() < 0.5 else old

    def shelve(self, seen: Any) -> None:
        """Husk, hvad der er i appen lige nu, efter hvad det hedder dér."""
        found: dict[str, list[tuple[str, str]]] = defaultdict(list)

        def look(value: Any, name: str, owner: str) -> None:
            if isinstance(value, list):
                for one in value:
                    look(one, name, owner)
            elif isinstance(value, dict):
                if isinstance(own := value.get("id"), str):
                    found[name].append((own, owner))
                if value.get("own") and isinstance(value["own"], str):  # en egen pakke hos PostMate
                    found["own"].append((value["own"], owner))
                for key, one in value.items():
                    look(one, str(key), own if isinstance(own, str) else owner)

        look(seen, "", "")
        self.shelves.update({k: found.get(k, []) for k in {*self.shelves, *found}})

    def right(self, raw: Any) -> Any:
        """Et opkald fra right.json med noget rigtigt på de tomme pladser."""
        rnd, picked = self.random, {}

        def fill(value: Any) -> Any:
            if isinstance(value, dict):
                return {k: fill(v) for k, v in value.items()}
            if isinstance(value, list):
                return [fill(v) for v in value]
            if not isinstance(value, str) or not value.startswith("$"):
                return value
            word = value[1:]
            if word.startswith("["):
                return rnd.choice(word[1:-1].split("|"))
            if word == "n":
                return rnd.choice([1, 2, 3, 5, 10, 20])
            if word == "day":
                return (date.today() + timedelta(days=rnd.randint(-3, 10))).isoformat()
            if word == "soon":
                return (
                    datetime.now().astimezone() + timedelta(hours=rnd.randint(1, 40))
                ).isoformat()
            if word in ("past", "now"):  # tre timer siden og nu
                back = timedelta(hours=3 if word == "past" else 0)
                return (datetime.now().astimezone() - back).isoformat()
            if word == "hours":
                first = (
                    datetime.now().astimezone().replace(hour=0, minute=0, second=0, microsecond=0)
                )
                return [{"start": (first + timedelta(hours=h)).isoformat(),
                         "end": (first + timedelta(hours=h + 1)).isoformat(),
                         "value": round(rnd.uniform(-0.2, 4), 3)} for h in range(48)]  # fmt: skip
            name, owner = word.rstrip("^"), word.endswith("^")
            if name not in picked:
                picked[name] = rnd.choice(self.shelves.get(name) or [("findes_ikke", "")])
            return picked[name][owner]

        return fill(raw)

    def learn(self, seen: Any) -> None:
        if isinstance(seen, list):
            for one in seen[:50]:
                self.learn(one)
        elif isinstance(seen, dict):
            for key in ("id", "name"):
                if isinstance(seen.get(key), str) and len(seen[key]) < 80:
                    self.live.append(seen[key])
            for key, one in seen.items():
                if isinstance(key, str) and 1 < len(key) < 60:
                    self.ids.append(key)
                if key in ("id", "key", "entity_id", "home") and isinstance(one, str):
                    self.ids.append(one)
                self.learn(one)
            del self.ids[:-4000]


class Line:
    """En forbindelse med mange opkald i gang på samme tid."""

    async def open(self, house: House, luck: Luck) -> Line:
        self.socket = await house.session.ws_connect(BASE + "/api/websocket", max_msg_size=0)
        await self.socket.receive_json()
        await self.socket.send_json({"type": "auth", "access_token": house.token})
        await self.socket.receive_json()
        self.luck, self.last = luck, 0
        self.waits: dict[int, asyncio.Future[Any]] = {}
        self.event: asyncio.Future[Any] = asyncio.get_running_loop().create_future()
        self.reader = asyncio.create_task(self.read())
        return self

    async def read(self) -> None:
        async for message in self.socket:
            rows = json.loads(message.data) if isinstance(message.data, str) else []
            for row in rows if isinstance(rows, list) else [rows]:
                wait = self.waits.pop(row.get("id"), None) if row.get("type") == "result" else None
                if wait and not wait.done():
                    wait.set_result(row)
                elif row.get("type") == "event":
                    self.luck.learn(row["event"])
                    self.luck.shelve(row["event"])
                    if not self.event.done():
                        self.event.set_result(row["event"])
        for wait in self.waits.values():
            if not wait.done():
                wait.set_exception(ConnectionError("forbindelsen er væk"))

    async def ask(self, message: dict[str, Any]) -> dict[str, Any]:
        self.last += 1
        wait = self.waits[self.last] = asyncio.get_running_loop().create_future()
        await self.socket.send_json({"id": self.last, **message})
        return await asyncio.wait_for(wait, WAIT)


class Stress:
    def __init__(self, seed: int) -> None:
        self.luck, self.bad = Luck(seed), []
        self.count: Counter[str] = Counter()
        self.unknown: Counter[str] = Counter()
        self.worked: set[str] = set()
        self.slowest = (0.0, "")
        self.real: list[dict[str, Any]] = []
        self.services: dict[str, Any] = {}
        self.actions = self.find_actions()
        path = ROOT / ".github/browser/right.json"
        self.right = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
        self.calls = self.right.get("calls") or []
        self.sure: Counter[str] = Counter()  # de rigtige opkald, og hvor mange gange de lykkedes
        self.refused: dict[str, Counter[str]] = defaultdict(Counter)

    def call(self, raw: dict[str, Any]) -> dict[str, Any]:
        """Kort skrevet i right.json: {"action", "data"} til skærmen, {"service", "data"} eller alt."""
        raw = self.luck.right(raw)
        if "service" in raw and "type" not in raw:
            answer = {"return_response": True} if raw.get("answer") else {}
            return {"type": "call_service", "domain": APP, "service": raw["service"],
                    "service_data": raw.get("data", {}), **answer}  # fmt: skip
        return raw if "type" in raw else {"type": f"{APP}/do", "data": {}, **raw}

    @staticmethod
    def find_actions() -> dict[str, list[str]]:
        """Skærmens handlinger og de felter, hver af dem læser, fra appens egen kode."""
        code, out = (CODE / "__init__.py").read_text(encoding="utf-8"), {}
        for name in ("ACTIONS", "ADMIN_ACTIONS"):
            table = re.search(rf"^{name}[^=]*= \{{(.*?)^\}}", code, re.MULTILINE | re.DOTALL)
            for key, made in re.findall(r'"([a-z_]+)": ([\w.]+)', table[1]) if table else []:
                body = re.search(
                    rf"^(?:async )?def {made}\(.*?(?=^\S)", code, re.MULTILINE | re.DOTALL
                )
                fields = re.findall(r'data(?:\.get\(|\[)"(\w+)"', body[0]) if body else []
                if key not in SKIP:
                    out[key] = sorted(set(fields))
        return out

    def message(self) -> dict[str, Any]:
        luck, rnd = self.luck, self.luck.random
        if rnd.random() < 0.04:
            action = rnd.choice(sorted(HUB))
            return {
                "type": "mates/do",
                "action": action,
                "data": {k: luck.value() for k in HUB[action]},
            }
        if self.real and rnd.random() < 0.3:
            old = json.loads(json.dumps(rnd.choice(self.real)))
            return {
                k: v if k in ("type", "action", "domain", "service") else luck.twist(v)
                for k, v in old.items()
            }
        if APP == "roommate" and rnd.random() < 0.9:
            return self.home()
        if self.services and (not self.actions or rnd.random() < 0.25):
            return self.service()
        if not self.actions:
            return self.home()
        action = rnd.choice(sorted(self.actions))
        data = {k: luck.field(k) for k in self.actions[action] if rnd.random() < 0.92}
        if rnd.random() < 0.1:
            data |= luck.table()
        return {"type": f"{APP}/do", "action": action, "data": data}

    def home(self) -> dict[str, Any]:
        """RoomMate har et opkald til hver ting."""
        luck, rnd = self.luck, self.luck.random
        plans = [m["plan"] for m in self.real if m.get("plan")] or [{}]
        kind = rnd.choice(
            [
                "save",
                "create",
                "update",
                "delete",
                "get",
                "restore",
                "undelete",
                "alerts",
                "insurance",
                "site",
            ]
        )
        out: dict[str, Any] = {"type": f"roommate/homes/{kind}"}
        if kind not in ("alerts", "create"):
            out["home"] = rnd.choice(["main", "main", rnd.choice(luck.ids), luck.value()])
        if kind == "save" or (kind == "create" and rnd.random() < 0.5):
            out["plan"] = luck.twist(rnd.choice(plans))
        if kind in ("create", "update"):
            out |= {k: luck.value() for k in ("name", "sidebar")[: 2 if kind == "update" else 1]}
        if kind == "alerts" and rnd.random() < 0.8:
            out["settings"] = luck.table()
        return out

    def service(self) -> dict[str, Any]:
        luck, rnd = self.luck, self.luck.random
        name = rnd.choice(sorted(self.services))
        data = {
            k: self.fits(f)
            for k, f in (self.services[name].get("fields") or {}).items()
            if rnd.random() < 0.7
        }
        out = {"type": "call_service", "domain": APP, "service": name, "service_data": data}
        if rnd.random() < 0.05:
            data |= luck.table()
        return out | ({"return_response": True} if "response" in self.services[name] else {})

    def fits(self, field: dict[str, Any]) -> Any:
        """Som regel noget, tjenesten tager imod, så den når længere end til at sige nej."""
        rnd, kind = self.luck.random, field.get("selector") or {}
        if rnd.random() < 0.8:
            if "number" in kind:
                low, high = (
                    float((kind["number"] or {}).get(k) or d) for k, d in (("min", 0), ("max", 100))
                )
                return rnd.choice([rnd.uniform(low, high), round(rnd.uniform(low, high))])
            if "select" in kind:
                rows = (kind["select"] or {}).get("options") or ["x"]
                row = rnd.choice(rows)
                return row["value"] if isinstance(row, dict) else row
            if "date" in kind:
                return f"2026-12-{rnd.randint(1, 31):02}"
            if "boolean" in kind:
                return rnd.random() < 0.5
            if (
                usual := field.get("example", field.get("default"))
            ) is not None and rnd.random() < 0.7:
                return usual
        return (
            rnd.choice(self.luck.live)
            if self.luck.live and rnd.random() < 0.5
            else self.luck.value()
        )

    async def one(self, line: Line) -> None:
        """Et opkald: et rigtigt, et næsten rigtigt eller noget helt skævt."""
        rnd = self.luck.random
        if not self.calls or rnd.random() < 0.5:
            await self.send(line, self.message())
            return
        at = rnd.randrange(len(self.calls))
        message = self.call(self.calls[at])
        if rnd.random() < 0.15:
            data = "service_data" if "service_data" in message else "data"
            await self.send(line, {**message, data: self.luck.twist(message.get(data) or {})})
            return
        await self.send(line, message, json.dumps(self.calls[at], ensure_ascii=False)[:160])

    async def send(self, line: Line, message: dict[str, Any], sure: str = "") -> None:
        name = message.get("action") or message.get("service") or message["type"]
        begun = time.monotonic()
        try:
            answer = await line.ask(message)
        except (TimeoutError, ConnectionError) as err:
            self.bad.append(f"{name} svarede ikke: {err!r} {json.dumps(message)[:600]}")
            return
        self.slowest = max(self.slowest, (round(time.monotonic() - begun, 1), name))
        if answer["success"]:
            self.count["ok"] += 1
            self.worked.add(name)
            self.sure[sure] += 1
            self.luck.learn(answer.get("result"))
            return
        code = answer["error"]["code"]
        self.count[code] += 1
        if sure:
            self.refused[sure][code if code != "bar" else answer["error"]["message"]] += 1
        if code == "unknown_error":  # er det appens skyld, står det også som et fejlspor i loggen
            self.unknown[
                f"{name}: {answer['error']['message'][:80]} {json.dumps(message)[:300]}"
            ] += 1

    async def burst(self, line: Line, size: int, seconds: float) -> None:
        end = time.monotonic() + seconds
        while time.monotonic() < end and len(self.bad) < 10:
            await asyncio.gather(*(self.one(line) for _ in range(size)))
            if APP == "menumate" and self.calls:
                rows = (await line.ask({"type": "get_states"}))["result"]
                book = await line.ask(self.call({"service": "get_recipes", "answer": True}))
                seen = [r["attributes"] for r in rows if APP in r["entity_id"]]
                self.luck.shelve([*seen, book.get("result")])

    async def state(self, house: House) -> dict[str, Any]:
        """Så mange af hver ting er der i appen."""
        line = await Line().open(house, Luck(0))
        if APP == "menumate":
            rows = (await line.ask({"type": "get_states"}))["result"]
            seen = {r["entity_id"]: r["state"] for r in rows if APP in r["entity_id"]}
        else:
            answer = await line.ask({"type": SUBSCRIBE})
            assert answer["success"], answer
            seen = await asyncio.wait_for(line.event, WAIT)
        await line.socket.close()
        assert seen, "appen fortæller intet"
        return {k: len(v) if isinstance(v, list | dict) else 0 for k, v in seen.items()} | (
            seen if APP == "menumate" else {}
        )

    async def again(self, house: House, server: Server, session: Any) -> Line:
        await server.start()
        await answers(session)
        await house.connect()
        await house.ready()
        await asyncio.sleep(1.5)
        line = await Line().open(house, self.luck)
        rows = (await line.ask({"type": "config_entries/get", "domain": APP}))["result"]
        assert rows and all(r["state"] == "loaded" for r in rows), rows
        return line

    def compare(self, what: str, old: dict[str, Any], new: dict[str, Any]) -> None:
        # Det, der er regnet ud, kan nå at skifte. Det gemte må ikke
        # En rejse og en smagning er nu, så de kommer ikke med i en backup
        moves = {"away", "paused", "tasting"} if what == "efter backup" else set()
        moves |= {"found", "mates", "today", "news", "hours", "guess", "late", "slow", "now"}
        lost = {k: (v, new.get(k)) for k, v in old.items() if k not in moves and v != new.get(k)}
        print(f"{what}: {lost or 'alt er der'}", flush=True)
        if lost and APP != "menumate":
            self.bad.append(f"{what} er det anderledes: {lost}")

    async def backup(self, house: House, line: Line) -> None:
        """Den samlede backup skal kunne laves og hentes ind igen, også med alt det skæve."""
        before = await self.state(house)
        made = await line.ask({"type": "mates/do", "action": "backup"})
        if not made["success"] or len(made["result"]["apps"]) != 1:
            self.bad.append(f"Der blev ikke lavet en backup: {made}")
            return
        head = {"Authorization": f"Bearer {house.token}"}
        async with house.session.get(BASE + "/api/mates/backup", headers=head) as answer:
            data = await answer.read()
        print(f"backup: {len(data) // 1000} kB", flush=True)
        await self.burst(line, 25, 3)
        async with house.session.post(
            BASE + "/api/mates/backup", headers=head, data=data
        ) as answer:
            seen = await answer.json()
        if answer.status != 200 or [a["state"] for a in seen["apps"]] != ["ok"]:
            self.bad.append(f"Appen kan ikke læse sin egen backup: {seen}")
            return
        did = await line.ask(
            {
                "type": "mates/do",
                "action": "restore",
                "data": {"apps": [APP], "settings": True, "preview": seen["preview"]},
            }
        )
        if not did["success"] or len(did["result"]["did"]) != 2:
            self.bad.append(f"Backuppen kunne ikke hentes ind: {did}")
        await asyncio.sleep(2)
        self.compare("efter backup", before, await self.state(house))

    async def run(self, server: Server, folder: Path, seconds: float) -> None:
        import aiohttp

        data = json.loads((ROOT / ".github/browser/data.json").read_text(encoding="utf-8"))
        async with aiohttp.ClientSession() as session:
            await answers(session)
            house = House(session)
            await house.begin()
            await house.ready()
            await house.install(data.get("setup") or {})
            await asyncio.sleep(2)
            for message in data["fill"]:
                self.luck.learn(await house.ask(message))
                self.real.append(message)
            for entity, state in self.luck.right(self.right.get("states") or {}).items():
                async with session.post(
                    f"{BASE}/api/states/{entity}",
                    json=state,
                    headers={"Authorization": f"Bearer {house.token}"},
                ) as answer:
                    assert answer.ok, (entity, answer.status)
            for message in self.right.get("first") or []:
                await house.ask(self.call(message))
            line = await Line().open(house, self.luck)
            if APP != "menumate":
                await line.ask({"type": SUBSCRIBE})
            known = (await line.ask({"type": "get_services"}))["result"].get(APP) or {}
            self.services = {k: v for k, v in known.items() if k not in SKIP}
            for size in (1, 25, 200):
                await self.burst(line, size, seconds / 3)
            await self.backup(house, line)
            before = await self.state(house)
            await asyncio.sleep(3)
            await server.stop()
            line = await self.again(house, server, session)
            self.compare("efter genstart", before, await self.state(house))
            for _ in range(3):  # strømmen går, mens der bliver gemt
                jobs = [asyncio.create_task(line.ask(self.message())) for _ in range(150)]
                await asyncio.sleep(self.luck.random.uniform(0.05, 0.8))
                server.hass.kill()
                await server.hass.wait()
                await asyncio.gather(*jobs, return_exceptions=True)
                for file in (folder / ".storage").glob(f"*{APP}*"):
                    if file.is_file():
                        json.loads(file.read_text(encoding="utf-8"))
                line = await self.again(house, server, session)
                await self.state(house)
            print("strømafbrydelse tre gange: ok")
            await line.socket.close()


async def main() -> int:
    seconds = float(sys.argv[1]) if len(sys.argv) > 1 else 60
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else random.randrange(1_000_000)
    print(f"{APP}, frø {seed}", flush=True)
    test = Stress(seed)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as name:
        folder = Path(name)
        (folder / "configuration.yaml").write_text(CONFIG + f"http: {{server_port: {PORT}}}\n")
        done = {"done": ["core_config", "analytics", "integration"]}
        (folder / ".storage").mkdir()
        (folder / ".storage/onboarding").write_text(
            json.dumps({"version": 4, "minor_version": 1, "key": "onboarding", "data": done})
        )
        (folder / "custom_components").mkdir()
        (folder / "custom_components" / APP).symlink_to(CODE)
        os.environ["SLOW_DISK"] = "0.2"  # så andre når noget, mens der bliver gemt
        server = Server(folder)
        await server.start()
        try:
            await test.run(server, folder, seconds)
        except Exception:
            print(server.log.read_text()[-4000:])
            raise
        finally:
            await server.stop()
        found = {t.strip().splitlines()[-1]: t for t in traces(server.log.read_text())}
    print(f"{sum(test.count.values())} opkald: {dict(test.count)}, langsomst {test.slowest}")
    names = [*test.actions, *test.services]
    if never := [n for n in names if n not in test.worked]:
        print("aldrig lykkedes:", ", ".join(never))
    if never := [json.dumps(c, ensure_ascii=False)[:160] for c in test.calls]:
        never = [f"{c} {dict(test.refused[c])}" for c in never if not test.sure[c]]
        print(f"{len(test.calls)} rigtige opkald, {len(never)} lykkedes aldrig", *never, sep="\n  ")
    for text, times in test.unknown.most_common(8):
        print(f"ukendt fejl {times} gange: {text}")
    bad = [*test.bad, *found.values()]
    print("\n\n".join(bad) or f"{APP}: ingen fejl")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
