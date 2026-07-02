import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import test from "node:test";

test("generated contracts match authored JSON Schema", () => {
  const result = spawnSync(
    process.execPath,
    ["scripts/generate-contracts.mjs", "--check"],
    { cwd: new URL("..", import.meta.url), encoding: "utf8" },
  );
  assert.equal(result.status, 0, result.stderr);
});
