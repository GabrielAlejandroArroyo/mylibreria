import assert from "node:assert/strict";
import { createRequire } from "node:module";
import test from "node:test";

const require = createRequire(import.meta.url);
const lib = require("../api/suno-cookie-lib.js");

test("normalize accepts eyJ prefix", () => {
  assert.equal(lib.normalizeCookie("eyJabc.def"), "__client=eyJabc.def");
});

test("normalize keeps multi cookie header", () => {
  const raw = "__client=eyJa; __session=sess";
  assert.equal(lib.normalizeCookie(raw), raw);
});

test("isUatOnly rejects real client", () => {
  assert.equal(lib.isUatOnly("__client=eyJlong"), false);
  assert.equal(lib.isUatOnly("__client_uat=123"), true);
});