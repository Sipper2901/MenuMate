import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";

test("Hurtige opskrifter kræver en kendt tid og respekterer søgning og favoritter", () => {
  const cards = new Map([["home-assistant", class {}]]);
  const context = {
    HTMLElement: class {}, window: {}, customElements: {
      get: (name) => cards.get(name), define: (name, card) => cards.set(name, card),
    },
  };
  const path = new URL("../custom_components/menumate/frontend/menumate-card.js", import.meta.url);
  vm.runInNewContext(fs.readFileSync(path, "utf8"), context);
  const card = Object.create(cards.get("menumate-card").prototype);
  card._in = { rbq: "æg" };
  card._rb = { quick20: true, tags: new Set(), fav: true };
  const recipe = { name:"Æg", favorite:true, minutes:20, tags:[], shown:[] };
  assert.equal(card._bookHit(recipe), true);
  for (const change of [{minutes:null},{minutes:0},{minutes:21},{name:"Ris"},{favorite:false}]) {
    assert.equal(card._bookHit({...recipe,...change}),false);
  }
});
