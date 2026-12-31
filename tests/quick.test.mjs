import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";

function makeCard() {
  const cards = new Map([["home-assistant", class {}]]);
  const context = {
    HTMLElement: class {}, window: {}, customElements: {
      get: (name) => cards.get(name), define: (name, card) => cards.set(name, card),
    },
  };
  const path = new URL("../custom_components/menumate/frontend/menumate-card.js", import.meta.url);
  vm.runInNewContext(fs.readFileSync(path, "utf8"), context);
  return Object.create(cards.get("menumate-card").prototype);
}

test("Hurtige opskrifter kræver en kendt tid og respekterer søgning og favoritter", () => {
  const card = makeCard();
  card._in = { rbq: "æg" };
  card._rb = { quick20: true, tags: new Set(), fav: true };
  const recipe = { name:"Æg", favorite:true, minutes:20, tags:[], shown:[] };
  assert.equal(card._bookHit(recipe), true);
  for (const change of [{minutes:null},{minutes:0},{minutes:21},{name:"Ris"},{favorite:false}]) {
    assert.equal(card._bookHit({...recipe,...change}),false);
  }
});

test("Dagens dato følger installationen ved årsskifte og sommertid", () => {
  const card = makeCard();
  card._hass = { config: { time_zone: "Europe/Copenhagen" } };
  assert.equal(card._todayIso(new Date("2026-12-31T22:59:59Z")), "2026-12-31");
  const midnight = new Date("2026-12-31T23:00:00Z");
  assert.equal(card._todayIso(midnight), "2027-01-01");
  assert.equal(card._todayIso(new Date("2026-06-30T22:00:00Z")), "2026-07-01");
  card._hass.config.time_zone = "UTC";
  assert.equal(card._todayIso(midnight), "2026-12-31");
});
