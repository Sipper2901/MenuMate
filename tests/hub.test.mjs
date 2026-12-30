import test from "node:test";
import assert from "node:assert/strict";
globalThis.HTMLElement = class {};
const { Hub } = await import("../custom_components/menumate/frontend/hub.js");
const root = () => ({ addEventListener() {}, querySelector() { return null; } });
const make = (id = "one") => new Hub(root(), { language: "da", user: { id } }, null);
const sample = { today: [], part: "day", setup: [], can_find: true };
test("Favoritter følger brugeren og giver ingen ekstra rettigheder", () => {
  const values = new Map();
  Object.defineProperty(globalThis, "localStorage", { configurable: true, value: {
    getItem: key => values.get(key), setItem: (key, value) => values.set(key, value),
  } });
  const hub = make();
  hub.data = { ...sample, admin: true };
  hub.form = () => new Set(["large", "simple", "post", "week"]);
  hub.act("apply");
  const next = make();
  next.data = sample;
  next.draw();
  assert.match(next.root.innerHTML, /box large/);
  assert.match(next.root.innerHTML, /data-v="week".*<details>/s);
  assert.doesNotMatch(next.root.innerHTML, /data-v="post"/);
  assert.deepEqual(make("two").layout.favorites, []);
  hub.act("reset");
  assert.deepEqual(make().layout.favorites, []);
  values.set(hub.layoutKey(), "{");
  assert.equal(make().layout.large, false);
});
test("Afbrudt forbindelse skjuler handlinger indtil nyt svar", async () => {
  const hub = make();
  hub.data = sample;
  hub.hass.callWS = async () => { throw new Error("offline"); };
  await hub.load();
  assert.match(hub.root.innerHTML, /data-a="retry"/);
  assert.doesNotMatch(hub.root.innerHTML, /data-v="trip"/);
  hub.hass.callWS = async () => sample;
  await hub.act("retry");
  assert.match(hub.root.innerHTML, /data-v="trip"/);
  assert.doesNotMatch(hub.root.innerHTML, /data-a="retry"/);
});
test("Godnat lover ikke at dørene er låst", async () => {
  const hub = make();
  hub.data = sample;
  hub.hass.callWS = async ({type}) => type === "mates/hub" ? sample : {};
  await hub.act("shut");
  assert.match(hub.root.innerHTML, /Anmodning sendt/);
  assert.doesNotMatch(hub.root.innerHTML, /dørene er låst/);
});
test("Dagens plan følger hjemmets dato og markerer samtidige tider og skøn", () => {
  const hub = make();
  hub.hass.config = { time_zone: "Europe/Copenhagen" };
  assert.equal(hub.homeDate(new Date("2026-03-29T22:30:00Z")), "2026-03-30");
  const day = hub.homeDate();
  hub.data = { ...sample, week: [{day,time:"09:00",text:"<møde>"},{day,time:"09:00",text:"Tog"},{day:"2020-01-01",text:"Gammel"}], saved:[{month:10,guess:true},{month:20}] };
  assert.equal(hub.briefing(), "");
  hub.layout.agenda = hub.layout.balance = true;
  const html = hub.briefing();
  assert.match(html, /Samme tidspunkt/);
  assert.match(html, /ca\. 30/);
  assert.doesNotMatch(html, /<møde>|Gammel/);
});
test("Søgning husker feltets tekst efter at shadow DOM skifter eventets target", async () => {
  const events = {};
  const view = { ...root(), addEventListener(name, fn) { events[name] = fn; }, querySelector() { return {}; } };
  const hub = new Hub(view, { language: "da", callWS: async ({data}) => ({found:[{text:data.text,url:""}]}) }, null);
  hub.page = "find";
  const event = {target:{name:"find",value:"filter"}};
  events.input(event);
  event.target = {};
  await new Promise(resolve => setTimeout(resolve, 320));
  assert.equal(hub.hits[0].text, "filter");
});
