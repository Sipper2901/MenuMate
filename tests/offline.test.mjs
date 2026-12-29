// Køres af test_card_js.py: node --test tests/offline.test.mjs
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

const file = new URL("../custom_components/menumate/frontend/offline.js", import.meta.url);
const { Outbox, WAIT, lost } = await import(`data:text/javascript,${encodeURIComponent(readFileSync(file, "utf8"))}`);

const phone = () => {
  const data = {};
  return { data, getItem: (k) => data[k] ?? null, setItem: (k, v) => (data[k] = v) };
};
const LISTS = [
  { store: "Netto", items: [{ key: "a", text: "Mælk", done: false }, { key: "b", text: "Brød", done: true }] },
  { store: "Andet", generic: true, items: [] },
];

test("krydser og nye varer ses med det samme", () => {
  const box = new Outbox(phone());
  box.tick("a", true);
  box.tick("b", false);
  box.add("Løg\n\n  Æg ", "");
  box.add("Is", "Netto");
  box.add("Kage", "Lidl");
  const [netto, other, lidl] = box.over(LISTS, "Indkøb");
  assert.deepEqual(netto.items.map((i) => [i.text, i.done]), [["Mælk", true], ["Brød", false], ["Is", false]]);
  assert.deepEqual(other.items.map((i) => i.text), ["Løg", "Æg"]);
  assert.equal(lidl.store, "Lidl");
  assert.equal(LISTS[0].items[0].done, false); // Home Assistants egne data må ikke ændres
});

test("det sidste kryds gælder, og den samme vare står der én gang", () => {
  const box = new Outbox(phone());
  box.tick("a", true);
  box.tick("a", false);
  box.add("Is");
  box.add("is");
  assert.equal(box.rows().length, 2);
  assert.equal(box.rows()[0].done, false);
});

test("en ny vare, der bliver krydset af, før den er sendt, er væk", () => {
  const box = new Outbox(phone());
  box.add("Is");
  const [list] = box.over([], "Indkøb");
  assert.equal(list.store, "Indkøb");
  assert.ok(list.items[0].key.startsWith(WAIT));
  box.tick(list.items[0].key, true);
  assert.deepEqual(box.rows(), []);
});

test("det overlever, at siden lukkes, og bliver sendt i rækkefølge", async () => {
  const store = phone();
  const first = new Outbox(store);
  first.tick("a", true);
  first.add("Is");
  const box = new Outbox(store);
  const sent = [];
  assert.deepEqual(await box.send(async (r) => sent.push(r.key || r.text)), { sent: 2, failed: [], lost: false });
  assert.deepEqual(sent, ["a", "Is"]);
  assert.deepEqual(box.rows(), []);
});

test("ryger forbindelsen igen, venter resten", async () => {
  const box = new Outbox(phone());
  for (const key of ["a", "b", "c"]) box.tick(key, true);
  const got = await box.send(async (r) => {
    if (r.key === "b") throw { success: false, error: { code: 3 } };
  });
  assert.equal(got.lost, true);
  assert.deepEqual(box.rows().map((r) => r.key), ["b", "c"]);
});

test("en vare, der ikke er på listen mere, stopper ikke de andre", async () => {
  const box = new Outbox(phone());
  for (const key of ["a", "b"]) box.tick(key, true);
  const got = await box.send(async (r) => {
    if (r.key === "a") throw { code: "service_validation_error", message: "væk" };
  });
  assert.equal(got.failed.length, 1);
  assert.equal(got.sent, 1);
  assert.deepEqual(box.rows(), []);
});

test("et kryds, der ændres, mens det bliver sendt, bliver sendt igen", async () => {
  const box = new Outbox(phone());
  box.tick("a", true);
  const sent = [];
  await box.send(async (r) => {
    sent.push(r.done);
    if (sent.length === 1) box.tick("a", false);
  });
  assert.deepEqual(sent, [true, false]);
});

test("kun én sender ad gangen", async () => {
  const box = new Outbox(phone());
  box.tick("a", true);
  const one = box.send(() => new Promise((ok) => setTimeout(ok, 5)));
  assert.equal(await box.send(async () => {}), null);
  await one;
});

test("ødelagt eller fuld hukommelse vælter ikke listen", () => {
  const broken = { getItem: () => "{ødelagt", setItem: () => { throw new Error("fuld"); } };
  const box = new Outbox(broken);
  assert.deepEqual(box.rows(), []);
  assert.deepEqual(box.kept(), []);
  box.tick("a", true);
  assert.equal(box.rows().length, 1);
  const none = new Outbox(null);
  none.keep(LISTS);
  assert.equal(none.kept().length, 2);
});

test("gamle ændringer bliver glemt", () => {
  let now = 1e12;
  const box = new Outbox(phone(), () => now);
  box.tick("a", true);
  now += 8 * 864e5;
  assert.deepEqual(box.rows(), []);
});

test("mistet forbindelse kendes på alle tre måder", () => {
  for (const err of [3, { code: 3 }, { error: { code: 3 } }]) assert.ok(lost(err));
  for (const err of [null, undefined, "x", { code: "unknown" }, new Error("x")]) assert.ok(!lost(err));
});
