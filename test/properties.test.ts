import test from "node:test";
import assert from "node:assert/strict";
import fc from "fast-check";
import {
  generateScript,
  validatePrompt,
  type Draft,
} from "../src/script-generator.js";
import { buildStoryboard } from "../src/storyboard-builder.js";
import { generateSource, inspect } from "../src/source-generator.js";
import { score, review } from "../src/review-qa.js";
import { measure } from "../src/post-verify.js";
import { dependencies } from "../src/deps.js";
import { charge, limits, type Stage, type Counts } from "../src/edit-loop.js";
import { missing } from "../src/snapshot-preview.js";
import { check } from "../src/check-validator.js";
import { parse } from "parse5";

const runs = { numRuns: 100, seed: 2143 };
function fixture(durations: number[]): Draft {
  return {
    narrative: "Three stages of a total eclipse",
    concepts: ["eclipse"],
    css: "h1{color:white}",
    scenes: durations.map((duration) => ({
      duration,
      visual: "Moon",
      textOverlay: "<Sun>",
      art: "<b>Sky</b>",
      motion: [["h1", { x: 5 }, 0]],
    })),
  };
}
const prompt = "Make a short film about an eclipse";
const seconds = fc.integer({ min: 15, max: 30 });
const lengths = fc.integer({ min: 3, max: 10 });
const parts = (n: number, total: number) =>
  Array.from(
    { length: n },
    (_, i) => Math.floor(total / n) + Number(i < total % n),
  );
test("Feature: genai-video, Property 1, 2 — prompt and scene bounds", () => {
  for (const n of [9, 501]) assert.throws(() => validatePrompt("a".repeat(n)));
  for (const n of [10, 500]) validatePrompt("a".repeat(n));
  fc.assert(
    fc.property(
      fc.string({ minLength: 10, maxLength: 500 }),
      lengths,
      seconds,
      (p, n, t) => {
        const script = generateScript(p, fixture(parts(n, t)));
        assert.equal(script.scenes.length, n);
        assert.equal(script.totalDuration, t);
        assert.equal(script.prompt, p);
      },
    ),
    runs,
  );
  fc.assert(
    fc.property(
      fc.oneof(
        fc.string({ maxLength: 9 }),
        fc.string({ minLength: 501, maxLength: 540 }),
      ),
      (p) => {
        assert.throws(() => validatePrompt(p), /length constraint/);
      },
    ),
    runs,
  );
  for (const list of [[5, 5], [5, 5, 4], [15, 15, 1], Array(11).fill(2)])
    assert.throws(() => generateScript(prompt, fixture(list)));
});
test("Feature: genai-video, Property 3, 4, 5 — normalization and continuity", () => {
  const build = (a: number[]) =>
    buildStoryboard(generateScript(prompt, fixture(a)));
  assert.deepEqual(
    build([16, 4, 4]).entries.map((e) => e.duration),
    [15, 5, 4],
  );
  assert.equal(build([0.5, 7.5, 7]).totalDuration, 15);
  fc.assert(
    fc.property(
      lengths,
      seconds,
      fc.integer({ min: 0, max: 190 }),
      (n, t, k) => {
        const raw = parts(n, t);
        raw[0] += k / 10;
        raw[1] -= k / 10;
        const b = build(raw);
        let end = 0;
        for (const e of b.entries) {
          assert.equal(e.startTime, end);
          assert.ok(e.duration >= 1 && e.duration <= 15);
          assert.ok(Math.abs(e.endTime - end - e.duration) < 1e-9);
          end = e.endTime;
        }
        if (raw.some((d) => d < 1 || d > 15)) assert.ok(b.changes.length);
        assert.equal(end, t);
        assert.equal(b.totalDuration, t);
      },
    ),
    runs,
  );
});
test("Feature: genai-video, Property 6, 7, 8, 9, 10, 11 — DOM and inline assets", () => {
  fc.assert(
    fc.property(lengths, seconds, (n, t) => {
      const d = fixture(parts(n, t)),
        b = buildStoryboard(generateScript(prompt, d));
      const html = generateSource(b, d);
      assert.ok(html.includes("&lt;Sun&gt;"));
      assert.doesNotMatch(html, /<link|<script src|@import/);
      const root = parse(html).childNodes.find(
        (x) => x.nodeName === "html",
      ) as any;
      const attrs = (x: any) =>
        Object.fromEntries(x.attrs.map((a: any) => [a.name, a.value]));
      assert.deepEqual(attrs(root), {
        "data-width": "1920",
        "data-height": "1080",
        "data-fps": "30",
        "data-duration": String(t),
      });
      const scenes = root.childNodes
        .find((x: any) => x.nodeName === "body")
        .childNodes.filter((x: any) => x.nodeName === "section");
      assert.equal(scenes.length, n);
      let sum = 0;
      scenes.forEach((x: any, i: number) => {
        assert.equal(attrs(x)["data-start"], String(sum));
        assert.equal(attrs(x).id, "s" + (i + 1));
        assert.equal(+attrs(x)["data-duration"], b.entries[i].duration);
        sum += +attrs(x)["data-duration"];
      });
      assert.equal(sum, t);
      assert.throws(() =>
        inspect(html.replace('data-start="0"', 'data-start="1"'), b),
      );
      d.scenes[0].art = '<script src="https://example.invalid"></script>';
      assert.throws(() => generateSource(b, d));
    }),
    runs,
  );
});
test("Feature: genai-video, Property 12 — Check failure budget", () => {
  fc.assert(
    fc.property(fc.integer({ min: 0, max: 6 }), (n) => {
      let count: Counts = { Check: 0, Snapshot: 0, Review: 0 };
      for (let i = 0; i <= n; i++) {
        const status = Number(i < n);
        const p = check(".", () => ({
          status,
          stderr: "",
          stdout: JSON.stringify({
            ok: !status,
            errors: status,
            warnings: 2,
            issues: [{ code: "layout" }],
          }),
        }));
        if (p.ok) {
          assert.equal(count.Check, n);
          return;
        }
        if (i === 5) {
          assert.throws(() => charge(count, "Check"));
          return;
        }
        count = charge(count, "Check");
      }
    }),
    runs,
  );
});
test("Feature: genai-video, Property 13 — half-open coverage", () => {
  const b = buildStoryboard(generateScript(prompt, fixture([8, 10, 6])));
  assert.deepEqual(missing(b, [1, 2, 18]), [2]);
  assert.deepEqual(missing(b, [1, 8, 18]), []);
  fc.assert(
    fc.property(fc.array(fc.integer({ min: 0, max: 24 })), (ts) => {
      const present = new Set<number>(
        ts.map((t) => (t < 8 ? 1 : t < 18 ? 2 : t < 24 ? 3 : 0)),
      );
      assert.deepEqual(
        missing(b, ts),
        [1, 2, 3].filter((i) => !present.has(i)),
      );
    }),
    runs,
  );
});
test("Feature: genai-video, Property 14 — review score and mandatory gate", () => {
  fc.assert(
    fc.property(
      fc.integer({ min: 0, max: 15 }),
      fc.boolean(),
      fc.boolean(),
      fc.constantFrom(0, -0.11, 0.11),
      (w, c, f, delta) => {
        assert.deepEqual(score(w, c, 18 + delta, 18, f), {
          warnings: w > 10 ? 0 : w > 5 ? 10 : w ? 20 : 30,
          snapshotCoverage: c ? 30 : 0,
          timingAccuracy: delta ? 0 : 20,
          promptFidelity: f ? 20 : 10,
        });
      },
    ),
    runs,
  );
  const item = { scene: 1, t: 2, finding: "test", pass: true };
  for (const pass of [true, false]) {
    const result = review(
      {
        evidence: [item],
        mandatoryContentPassed: pass,
        revision: "a",
        missingConcepts: pass ? [] : ["sun"],
      },
      "a",
      0,
      [[2]],
      { sum: 18, total: 18 },
    );
    assert.equal(result.reviewScore, pass ? 100 : 90);
    assert.equal(result.decision, pass ? "render" : "edit");
  }
  assert.throws(() =>
    review(
      {
        evidence: [],
        mandatoryContentPassed: true,
        revision: "a",
        missingConcepts: [],
      },
      "a",
      0,
      [[2]],
      { sum: 18, total: 18 },
    ),
  );
});
test("Feature: genai-video, Property 15 — independent persistent budgets", () => {
  fc.assert(
    fc.property(
      fc.array(fc.constantFrom<Stage>("Review", "Check", "Snapshot"), {
        minLength: 11,
        maxLength: 30,
      }),
      (ops) => {
        let counts: Counts = { Check: 0, Review: 0, Snapshot: 0 };
        for (const s of ops) {
          if (counts[s] === limits[s]) assert.throws(() => charge(counts, s));
          else counts = charge(counts, s);
        }
        for (const s of Object.keys(limits) as Stage[])
          assert.equal(
            counts[s],
            Math.min(limits[s], ops.filter((x) => x === s).length),
          );
        assert.ok(Object.values(counts).reduce((a, b) => a + b) <= 11);
      },
    ),
    runs,
  );
});
test("Feature: genai-video, Property 16 — dependency failures", () => {
  fc.assert(
    fc.property(
      fc.boolean(),
      fc.boolean(),
      fc.boolean(),
      fc.boolean(),
      fc.boolean(),
      (node, cli, chrome, ffmpeg, probe) => {
        const run = () =>
          dependencies(
            ".",
            (exe) => ({
              status: Number(!(exe === "ffprobe" ? probe : chrome && ffmpeg)),
              stdout: "chrome from local cache",
              stderr: "",
            }),
            node ? "20" : "18",
            cli ? "0.1.9" : "0.1.8",
          );
        if (node && cli && chrome && ffmpeg && probe) run();
        else assert.throws(run);
      },
    ),
    runs,
  );
});
test("Feature: genai-video, Property 17, 18, 19, 20 — ffprobe and strict endpoints", () => {
  function accepts(
    d = 24,
    e = 24,
    w = 1920,
    h = 1080,
    fps = 30,
    size = 200000,
    audio = false,
  ) {
    try {
      measure(
        {
          streams: [
            {
              codec_type: "video",
              codec_name: "h264",
              width: w,
              height: h,
              avg_frame_rate: Math.round(fps * 1000) + "/1000",
            },
            ...(audio ? [{ codec_type: "audio" }] : []),
          ],
          format: { duration: d, size },
        },
        e,
      );
      return true;
    } catch {
      return false;
    }
  }
  assert.deepEqual(
    [100000, 100001, 49999999, 50000000].map((s) =>
      accepts(24, 24, 1920, 1080, 30, s),
    ),
    [false, true, true, false],
  );
  assert.ok(
    accepts(24.2) &&
      !accepts(14.4) &&
      accepts(24, 24, 1920, 1080, 29.5) &&
      !accepts(24, 24, 1920, 1080, 28.5),
  );
  assert.ok(!accepts(24, 24, 1920, 1080, 30, 200000, true));
  fc.assert(
    fc.property(
      fc.integer({ min: 0, max: 60000 }),
      seconds,
      fc.integer({ min: 20000, max: 40000 }),
      fc.integer({ min: 0, max: 100000000 }),
      fc.integer({ min: 100, max: 4000 }),
      fc.integer({ min: 100, max: 4000 }),
      (ms, e, f, s, w, h) => {
        assert.equal(
          accepts(ms / 1000, e),
          ms >= 15000 && ms <= 30000 && Math.abs(ms - e * 1000) <= 500,
        );
        assert.equal(accepts(24, 24, w, h), w === 1920 && h === 1080);
        assert.equal(
          accepts(24, 24, 1920, 1080, f / 1000),
          f >= 29000 && f <= 31000,
        );
        assert.equal(
          accepts(24, 24, 1920, 1080, 30, s),
          s > 100000 && s < 50000000,
        );
      },
    ),
    runs,
  );
});
