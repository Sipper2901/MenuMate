"""Prøver appen i et rigtigt Home Assistant med en rigtig browser. Filen er ens i alle Mate-apps.

Den installerer appen, som man selv gør det, lægger lidt i den (data.json), åbner siden og alle kort på
en telefon og en stor skærm og trykker tilfældigt på alt. Først genstarter den Home Assistant, mens
siden er åben, og ser, om noget nyt kommer frem bagefter ("after" i data.json). Har appen sin egen
extra.py, bliver den også kørt. Den fejler, hvis appen giver en fejl i browseren eller et fejlspor i
loggen. Home Assistant må kun tale med sig selv imens.

    pip install playwright && playwright install chromium
    python .github/browser/run.py [sekunder] [frø]
"""

# ruff: noqa: E501
from __future__ import annotations

import asyncio
import importlib.util
import json
import os
import random
import re
import signal
import socket
import sys
import tempfile
from contextlib import suppress
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
APP = next((ROOT / "custom_components").glob("*/manifest.json")).parent.name
with socket.socket() as _free:
    _free.bind(("127.0.0.1", 0))
    PORT = _free.getsockname()[1]
BASE = f"http://127.0.0.1:{PORT}"
CONFIG = """
homeassistant: {name: Test, latitude: 55.4, longitude: 10.4, time_zone: Europe/Copenhagen,
  language: da, country: DK, currency: DKK}
frontend:
config:
lovelace:
person:
conversation:
recorder:
logger: {default: warning}
"""
# Et løfte, der bliver afvist med et objekt, står ellers bare som "Object" i browseren
REFUSED = """window.addEventListener("unhandledrejection", (e) => {
  if (!(e.reason instanceof Error)) console.warn("Afvist: " + JSON.stringify(e.reason));
});"""
# Står der noget, som kun en fejl i koden kan skrive? Kun i appens egne elementer, og hvert sted én gang
STRANGE = """(() => {
  const odd = /Invalid Date|\\bNaN\\b|\\bundefined\\b|\\[object \\w+\\]|\\$\\{/, told = new Set();
  const check = (text, where) => {
    if (!odd.test(text || "") || told.has(where + text)) return;
    told.add(where + text);
    console.warn("Underligt: " + where + ": " + text.trim().slice(0, 200));
  };
  const walk = (root, app) => root.childNodes.forEach((n) => {
    if (n.nodeType === 3 && app) check(n.data, app);
    if (n.nodeType !== 1 || ["STYLE", "SCRIPT"].includes(n.nodeName)) return;
    const ours = app || (/^(APP|mates)-/.test(n.localName) ? n.localName : "");
    if (ours) for (const a of ["title", "aria-label", "placeholder", "href", "src", "value"]) check(n.getAttribute(a), ours + " " + a);
    if (n.shadowRoot) walk(n.shadowRoot, ours);
    walk(n, ours);
  });
  setInterval(() => document.body && walk(document.body, ""), 400);
})()""".replace("APP", APP)
# Tryk på én tilfældig knap, eller skriv i ét tilfældigt felt, i appens egne elementer
PRESS = """([app, r1, r2]) => {
  const all = [], mine = (e) => e.localName.startsWith(app + "-") || e.localName.startsWith("mates-");
  const walk = (root, inside) => root.querySelectorAll("*").forEach((e) => {
    const ours = inside || mine(e);
    if (ours) all.push(e);
    if (e.shadowRoot) walk(e.shadowRoot, ours);
  });
  walk(document, false);
  const can = "button,a[href],select,summary,input,textarea,[data-act],[role=button]";
  let list = all.filter((e) => e.matches(can) && !e.disabled && e.checkVisibility({ checkVisibilityCSS: true }));
  const top = list.filter((e) => e.closest("dialog[open]"));
  if (top.length && r2 < 0.95) list = top;
  if (!list.length) return null;
  const e = list[Math.floor(r1 * list.length)], tell = (t) => e.dispatchEvent(new Event(t, { bubbles: true, composed: true }));
  if (e.type === "file") return "file";
  if (e.localName === "select") { e.selectedIndex = Math.floor(r2 * e.options.length); tell("change"); }
  else if (e.matches("textarea,input:not([type=checkbox],[type=radio],[type=range],[type=button],[type=submit])")) {
    const some = { number: ["", "0", "-1", "12.5", "99999"], date: ["", "2028-02-29"], time: ["", "07:30"], color: ["#ff0000"], month: ["", "2026-12"] };
    const from = some[e.type] || ["", "Æble", "<b>x</b>", "12,5", "a".repeat(300)];
    e.value = from[Math.floor(r2 * from.length)]; tell("input"); tell("change");
  } else e.click();
  return `${e.localName}.${e.dataset.act || e.name || e.id || (e.textContent || "").trim().slice(0, 20)}`;
}"""
FIND = """(name) => {
  const find = (root) => { for (const e of root.querySelectorAll("*")) {
    if (e.localName === name) return e;
    const inner = e.shadowRoot && find(e.shadowRoot);
    if (inner) return inner; } };
  const e = find(document);
  return !!e && ((e.shadowRoot || e).childElementCount > 0) && e.getBoundingClientRect().height > 40;
}"""


# Al tekst på siden, også inde i elementerne
TEXT = """() => {
  let out = "";
  const walk = (root) => root.childNodes.forEach((n) => {
    if (n.nodeType === 3) out += n.data + " ";
    else if (n.nodeType === 1 && !["STYLE", "SCRIPT"].includes(n.nodeName)) { if (n.shadowRoot) walk(n.shadowRoot); walk(n); }
  });
  walk(document.body);
  return out;
}"""


def serve(folder: str) -> None:
    """Home Assistant, der ikke kan nå ud på nettet, så en test aldrig rammer andres tjenester."""
    real = socket.socket.connect

    def connect(self: socket.socket, address: Any) -> None:
        if isinstance(address, tuple) and str(address[0]) not in ("127.0.0.1", "::1"):
            raise OSError("Testen må ikke gå på nettet")
        return real(self, address)

    socket.socket.connect = connect  # type: ignore[method-assign]
    from homeassistant.__main__ import main

    if wait := float(os.environ.get("SLOW_DISK") or 0):
        from homeassistant.helpers.storage import Store

        save = Store.async_save

        async def slow(self: Any, data: Any) -> None:
            await save(self, data)
            await asyncio.sleep(random.uniform(0, wait))

        Store.async_save = slow  # type: ignore[method-assign]
    sys.argv = ["hass", "-c", folder]
    sys.exit(main())


class House:
    """Forbindelsen til Home Assistant, som den, der er logget ind."""

    def __init__(self, session: Any) -> None:
        self.session, self.head, self.token, self.last = session, {}, "", 0

    async def post(self, path: str, **more: Any) -> dict[str, Any]:
        async with self.session.post(BASE + path, headers=self.head, **more) as answer:
            assert answer.status < 300, f"{path}: {answer.status} {await answer.text()}"
            return await answer.json()

    async def begin(self) -> None:
        """Lav brugeren, og log ind."""
        user = {"client_id": BASE + "/", "name": "Test", "username": "test", "password": "test1234"}
        code = await self.post("/api/onboarding/users", json={**user, "language": "da"})
        form = {"grant_type": "authorization_code", "code": code["auth_code"]}
        self.token = (await self.post("/auth/token", data={**form, "client_id": BASE + "/"}))[
            "access_token"
        ]
        self.head = {"Authorization": f"Bearer {self.token}"}
        await self.connect()

    async def connect(self) -> None:
        self.ws = await self.session.ws_connect(BASE + "/api/websocket")
        await self.ws.receive_json()
        await self.ws.send_json({"type": "auth", "access_token": self.token})
        await self.ws.receive_json()

    async def ask(self, message: dict[str, Any]) -> Any:
        self.last += 1
        await self.ws.send_json({"id": self.last, **message})
        while (answer := await self.ws.receive_json(timeout=30)).get("id") != self.last or answer[
            "type"
        ] != "result":
            pass
        assert answer["success"], f"{message}: {answer['error']}"
        return answer["result"]

    async def ready(self) -> None:
        """Vent, til Home Assistant er helt startet og har hentet sine pakker."""
        for _ in range(360):
            if (await self.ask({"type": "get_config"}))["state"] == "RUNNING":
                return
            await asyncio.sleep(0.5)
        raise AssertionError("Home Assistant blev aldrig startet helt")

    async def install(self, fields: dict[str, Any]) -> None:
        url = "/api/config/config_entries/flow"
        step = await self.post(url, json={"handler": APP})
        for _ in range(5):
            if step["type"] != "form":
                break
            names = [f["name"] for f in step["data_schema"]]
            data = {k: v for k, v in fields.items() if k in names}
            step = await self.post(f"{url}/{step['flow_id']}", json=data)
            assert not step.get("errors"), step["errors"]
        assert step["type"] == "create_entry", step


# Appens første spørgsmål når aldrig frem, som når forbindelsen går lige i det øjeblik
# Husk, hvilke numre appen følger med under, så prøven kan melde dem fra bag om ryggen på den
OURS = """(() => {
  const send = WebSocket.prototype.send;
  WebSocket.prototype.send = function (text) {
    for (const m of typeof text === "string" ? [JSON.parse(text)].flat() : []) {
      if (!/^\\w+mate\\/.*subscribe$/.test(m.type || "")) continue;
      if (window.vores?.socket !== this) window.vores = { socket: this, ids: [] };
      window.vores.ids.push(m.id);
    }
    return send.call(this, text);
  };
})()"""
# Numrene begynder forfra efter en genstart, så Home Assistant kan komme til at melde vores fra
MIXED = """async () => {
  const { connection } = document.querySelector("home-assistant").hass;
  for (const subscription of [...window.vores.ids]) {
    await connection.sendMessagePromise({ type: "unsubscribe_events", subscription }).catch(() => {});
    connection.commands.delete(subscription);
  }
}"""
LOST = f"""(() => {{
  const send = WebSocket.prototype.send;
  let first;
  WebSocket.prototype.send = function (text) {{
    const app = typeof text === "string" && /"type":"{APP}\\/(homes\\/)?subscribe"/.test(text);
    if (app && (first ||= this) === this) {{ window.tabt = true; return; }}
    return send.call(this, text);
  }};
}})()"""


class Server:
    """Home Assistant i sit eget program, så det kan genstartes."""

    def __init__(self, folder: Path) -> None:
        self.folder, self.log, self.hass = folder, folder / "log.txt", None

    async def start(self) -> None:
        with self.log.open("a") as log:
            self.hass = await asyncio.create_subprocess_exec(
                sys.executable, __file__, "--hass", str(self.folder), stdout=log, stderr=log
            )

    async def stop(self) -> None:
        if self.hass is None:
            return
        if self.hass.returncode is None:
            self.hass.send_signal(signal.SIGTERM)
        try:
            await asyncio.wait_for(self.hass.wait(), 40)
        except TimeoutError:
            self.hass.kill()
            await self.hass.wait()


async def answers(session: Any) -> None:
    """Vent, til Home Assistant svarer."""
    for _ in range(240):  # første gang henter det selv sine pakker
        try:
            async with session.get(BASE + "/manifest.json") as answer:
                if answer.status == 200:
                    return
        except OSError:
            pass
        await asyncio.sleep(0.5)


async def new_page(
    browser: Any, house: House, width: int, where: str, bad: list, done: list
) -> Any:
    """En side, der er logget ind, kun kan tale med Home Assistant og skriver fejl i bad."""
    page = await browser.new_page(viewport={"width": width, "height": 850}, locale="da-DK")
    page.set_default_timeout(20000)

    async def local(route: Any) -> None:
        await (
            route.continue_()
            if route.request.url.startswith((BASE, "data:", "blob:"))
            else route.abort()
        )

    def crashed(err: Any) -> None:
        stack = err.stack or ""
        if APP in stack or (
            stack and "http" not in stack and stack != "Object"
        ):  # en fejl i Home Assistant selv er ikke vores
            bad.append(f"{where} efter {done[-3:]}: {stack[:600]}")

    def wrote(line: Any) -> None:
        ours = line.type == "error" and APP in (line.location or {}).get("url", "")
        if "Not allowed to launch" in line.text:  # et link til telefonen, og her er ingen telefon
            return
        if ours or line.text.startswith(("Afvist: ", "Underligt: ")):
            bad.append(f"{where} efter {done[-3:]}: {line.text[:600]}")

    await page.route(re.compile("^http"), local)
    page.on("pageerror", crashed)
    page.on("console", wrote)
    page.on("popup", lambda tab: asyncio.ensure_future(tab.close()))
    page.on("dialog", lambda box: asyncio.ensure_future(box.dismiss()))
    login = {"access_token": house.token, "token_type": "Bearer", "expires_in": 1800, "hassUrl": BASE,
             "clientId": BASE + "/", "expires": 4e12, "refresh_token": ""}  # fmt: skip
    await page.add_init_script(STRANGE)
    await page.add_init_script(
        f"localStorage.setItem('hassTokens', {json.dumps(json.dumps(login))})"
    )

    return page


async def restart(
    browser: Any, house: House, server: Server, path: str, name: str, after: Any
) -> list[str]:
    """Genstart Home Assistant med siden åben. Noget nyt skal komme frem, uden at den bliver hentet igen.

    Den anden side mister forbindelsen, mens den venter på sit allerførste svar."""
    bad: list[str] = []
    press, pages = after.get("press"), []
    for where in ("under en genstart", "midt i en genstart"):
        page = await new_page(browser, house, 390, f"{path} {where}", bad, [])
        await page.add_init_script(OURS)
        if pages:
            await page.add_init_script(LOST)
        await page.goto(BASE + path, timeout=90000)
        await page.wait_for_function(FIND, arg=name, timeout=90000)
        if press and not pages:
            await page.locator(press).first.click()
        if APP != "menumate":  # genstartes der, før siden har spurgt, prøves der noget andet
            asked = "window.tabt" if pages else "window.vores"
            await page.wait_for_function(f"!!{asked}", timeout=90000)
        await page.evaluate("window.samme = true")
        pages.append(page)
    await house.ws.close()
    await server.stop()
    await asyncio.sleep(2)
    await server.start()
    await answers(house.session)
    await house.connect()
    await house.ready()
    if APP != "menumate":  # den følger sine sensorer og har ikke en forbindelse for sig selv
        for page in pages:
            await page.wait_for_function("window.vores?.socket.readyState === 1", timeout=60000)
            await page.evaluate(MIXED)
    for message in after["send"]:
        await house.ask(message)
    for page, where in zip(pages, ("under", "midt i"), strict=True):
        try:
            if press and where == "midt i":
                await page.locator(press).first.click(timeout=60000)
            await page.wait_for_function(
                f"(text) => ({TEXT})().includes(text)", arg=after["see"], timeout=60000
            )
            if where == "midt i" and APP != "menumate" and not await page.evaluate("window.tabt"):
                bad.append(f"{path}: prøven tabte ikke noget, så den prøver ikke noget")
            if not await page.evaluate("window.samme"):
                bad.append(f"{path}: siden blev hentet igen {where} genstarten")
        except Exception:
            await page.screenshot(path=str(ROOT / "browser-fejl.png"))
            seen = " ".join((await page.evaluate(TEXT)).split())
            bad.append(
                f"{path}: {after['see']!r} kom aldrig frem {where} en genstart. {seen[-600:]}"
            )
        await page.close()
    print(f"{path}: genstartet", flush=True)
    return bad


async def play(
    browser: Any, house: House, path: str, name: str, width: int, luck: Any
) -> list[str]:
    """Åbn siden, se at appen er der, og tryk løs. Svarer med fejlene."""
    seconds, seed = luck
    pick, bad, done = random.Random(f"{seed}{path}{width}"), [], []
    where = f"{path} ({width} px)"
    page = await new_page(browser, house, width, where, bad, done)
    await page.add_init_script(REFUSED)

    async def visit() -> float:
        """Åbn siden, og svar med, hvor længe der gik. GitHubs maskiner er langsomme den første gang."""
        clock = asyncio.get_running_loop().time
        start = clock()
        await page.goto(BASE + path, timeout=90000)
        while clock() - start < 90:
            if await page.evaluate(FIND, name):
                return clock() - start
            await asyncio.sleep(0.25)
        await page.screenshot(path=str(ROOT / "browser-fejl.png"))
        seen = await page.evaluate("document.body.innerText.slice(0, 500)")
        known = await page.evaluate("(name) => !!customElements.get(name)", name)
        raise AssertionError(
            f"{where}: {name} blev aldrig vist. Hentet: {known}. {seen!r} {bad[:3]}"
        )

    print(f"{where}: åbnet på {await visit():.0f} s", flush=True)
    end = asyncio.get_running_loop().time() + seconds
    while asyncio.get_running_loop().time() < end:
        if BASE + path not in page.url:
            await visit()
        try:
            did = await page.evaluate(PRESS, [APP, pick.random(), pick.random()])
        except Exception as err:  # siden skiftede midt i trykket
            if "context was destroyed" not in str(err) and "navigation" not in str(err):
                bad.append(f"{where} efter {done[-3:]}: {str(err)[:600]}")
            did = None
        if did:
            done.append(did)
        if pick.random() < 0.06:
            await page.keyboard.press("Escape")
        await asyncio.sleep(0.05 + pick.random() * 0.08)
    await visit()  # den skal stadig kunne åbnes bagefter
    print(f"{where}: {len(done)} tryk, {len(set(done))} forskellige", flush=True)
    await page.close()
    if not done:
        bad.append(f"{where}: der var intet at trykke på")
    return bad


def traces(log: str) -> list[str]:
    """Fejlspor i loggen, der går gennem appen."""
    blocks = re.split(r"^(?=\d{4}-\d\d-\d\d )", log, flags=re.MULTILINE)
    return [b[-1500:] for b in blocks if "Traceback" in b and f"custom_components/{APP}/" in b]


def cards() -> list[str]:
    """Alle de kort, appen selv melder til Home Assistants liste over kort."""
    found: set[str] = set()
    for file in (ROOT / "custom_components" / APP / "frontend").glob("*.js"):
        text = file.read_text(encoding="utf-8")
        found |= set(re.findall(rf"""type:\s*["']({APP}-[a-z-]+|mates-card)["']""", text))
    assert f"{APP}-card" in found, found
    return sorted(found)


async def test(server: Server, luck: Any) -> list[str]:
    import aiohttp
    from playwright.async_api import async_playwright

    data = json.loads((HERE / "data.json").read_text())
    async with aiohttp.ClientSession() as session:
        await answers(session)
        house = House(session)
        await house.begin()
        await house.ready()
        with suppress(
            AssertionError
        ):  # ellers går Home Assistant tilbage til port 8123 efter 5 minutter
            await house.ask({"type": "http/config/promote"})
        await house.install(data.get("setup") or {})
        for message in data["fill"]:
            await house.ask(message)
        dash = {"type": "lovelace/dashboards/create", "url_path": "mate-test", "title": "Test"}
        await house.ask({**dash, "mode": "storage"})
        kinds = cards()
        views = [{"path": k, "title": k, "cards": [{"type": f"custom:{k}"}]} for k in kinds]
        await house.ask(
            {"type": "lovelace/config/save", "url_path": "mate-test", "config": {"views": views}}
        )
        places = [(f"/mate-test/{k}", k) for k in kinds]
        if APP in await house.ask({"type": "get_panels"}):
            places.append((f"/{APP}", f"{APP}-panel"))
        async with async_playwright() as p:
            args = ["--use-gl=swiftshader", "--enable-unsafe-swiftshader", "--no-proxy-server"]
            args.append(
                "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1"
            )  # intet internet
            browser = await p.chromium.launch(args=args, executable_path=os.environ.get("CHROMIUM"))
            # Siden, hvis appen har en, ellers dens første kort
            path, name = next(
                (x for x in places if x[1] == f"{APP}-panel"), places[kinds.index(f"{APP}-card")]
            )
            found = [await restart(browser, house, server, path, name, data["after"])]
            if (HERE / "extra.py").exists():
                spec = importlib.util.spec_from_file_location("extra", HERE / "extra.py")
                extra = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(extra)
                bad: list[str] = []
                page = await new_page(browser, house, 1200, "extra.py", bad, [])
                try:
                    await extra.run(page, house, BASE)
                except Exception:
                    await page.screenshot(path=str(ROOT / "browser-fejl.png"))
                    raise
                await page.close()
                found.append(bad)
            for x in places:  # to sider ad gangen, så maskinen kan følge med
                small = x[1] not in (f"{APP}-card", f"{APP}-panel")
                time = (min(luck[0], 10), luck[1]) if small else luck
                found += await asyncio.gather(
                    *(play(browser, house, *x, width, time) for width in (390, 1200))
                )
            await browser.close()
    return list(dict.fromkeys(line for rows in found for line in rows))


async def main() -> int:
    luck = [int(x) for x in sys.argv[1:3]] + [30, 1][len(sys.argv) - 1 :]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as name:
        folder = Path(name)
        (folder / "configuration.yaml").write_text(CONFIG + f"http: {{server_port: {PORT}}}\n")
        # Resten af velkomsten henter vejr, tale og radio, som testen ikke skal bruge
        done = {"done": ["core_config", "analytics", "integration"]}
        (folder / ".storage").mkdir()
        (folder / ".storage/onboarding").write_text(
            json.dumps({"version": 4, "minor_version": 1, "key": "onboarding", "data": done})
        )
        (folder / "custom_components").mkdir()
        (folder / "custom_components" / APP).symlink_to(ROOT / "custom_components" / APP)
        server = Server(folder)
        await server.start()
        try:
            bad = await test(server, luck)
        except Exception:
            print(server.log.read_text()[-4000:])
            raise
        finally:
            await server.stop()
        bad += traces(server.log.read_text())
    print("\n\n".join(bad) or f"{APP}: ingen fejl")
    return bool(bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--hass"]:
        serve(sys.argv[2])
    sys.exit(asyncio.run(main()))
