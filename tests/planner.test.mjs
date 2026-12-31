import test from "node:test";
import assert from "node:assert/strict";
import * as mod from "../custom_components/menumate/frontend/planner.js";

test("MenuMate · planner", () => {
assert.equal(mod.portion([]),null);
assert.equal(mod.portion(["2","3","bad"]),3);
});
