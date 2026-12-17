import { render } from "../dist/src/renderer.js";
import { verify } from "../dist/src/post-verify.js";
import { check } from "../dist/src/check-validator.js";
import { snapshot } from "../dist/src/snapshot-preview.js";
import { mkdirSync, mkdtempSync, copyFileSync } from "node:fs";
import { resolve, join } from "node:path";
import assert from "node:assert/strict";
mkdirSync("runs", { recursive: true });
const root = mkdtempSync(resolve("runs/poc-repeat-"));
const results = [];
for (const letter of ["A", "B"]) {
  const dir = join(root, letter);
  mkdirSync(dir);
  copyFileSync("poc/gm/index.html", join(dir, "index.html"));
  if (letter === "A") {
    const report = check(dir);
    assert.equal(report.ok, true);
    const shots = snapshot(dir, {
      entries: [
        { index: 1, startTime: 0, endTime: 8 },
        { index: 2, startTime: 8, endTime: 18 },
        { index: 3, startTime: 18, endTime: 24 },
      ],
    });
    assert.deepEqual(shots.missing, []);
    console.log(
      "Check warnings",
      report.warnings,
      "frames",
      shots.files.length,
    );
  }
  console.log(render(dir));
  const { duration_s, resolution, fps } = verify(dir, 24, 0);
  results.push({ duration_s, resolution, fps });
}
assert.deepEqual(results[0], results[1]);
console.log("PASS R8.5", results);
