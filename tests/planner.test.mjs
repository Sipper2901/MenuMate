import test from "node:test";
import assert from "node:assert/strict";
import * as mod from "../custom_components/menumate/frontend/planner.js";

test("MenuMate · planner", () => {
assert.equal(mod.portion([]),null);
assert.equal(mod.portion(["2","3","bad"]),3);
});

test("MenuMate · lokale forslag", () => {
const meal={date:"2027-01-03",dish:"Demo",ingredients:["2 carrots"],estimated_cost:5};
const k=mod.kitchen([meal,{...meal,allergy:["demo"],estimated_cost:1},{...meal,estimated_cost:7}], [{name:"carrot",expires:"2027-01-03"},{name:"carrot",expires:"2027-01-01"}],"2027-01-02");
assert.equal(k.best.matches.length,1);
assert.equal(k.cheap,meal);
});

test("Demoen bruger separate eksempler uden forbindelse til hjemmet", () => {
  const one=mod.example(true), two=mod.example(false);
  assert.equal(one.sample,true);
  const h=one._hass||one._h;
  assert.equal(h.callWS,undefined);
  assert.equal(h.connection,undefined);
  assert.notEqual(h.states,(two._hass||two._h).states);
});
