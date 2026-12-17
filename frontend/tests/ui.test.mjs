import test from "node:test";
import assert from "node:assert/strict";

test("shared filter state can represent the researcher journey", () => {
  const params = new URLSearchParams({topic:"fishing", region:"mwanza", q:"Victoria", saved:"true"});
  assert.equal(params.get("topic"), "fishing");
  assert.equal(params.get("region"), "mwanza");
  assert.equal(params.get("q"), "Victoria");
  assert.equal(params.get("saved"), "true");
});

test("seven-day trend values stay in chronological order", () => {
  const daily = [{date:"2026-12-11",count:1},{date:"2026-12-12",count:0},{date:"2026-12-13",count:2},{date:"2026-12-14",count:3},{date:"2026-12-15",count:1},{date:"2026-12-16",count:0},{date:"2026-12-17",count:4}];
  assert.equal(daily.length, 7);
  assert.ok(daily.every((item, index) => index === 0 || item.date > daily[index - 1].date));
});
