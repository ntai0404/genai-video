import test from "node:test";
import assert from "node:assert/strict";
import {
  mkdirSync,
  mkdtempSync,
  readFileSync,
  writeFileSync,
  existsSync,
} from "node:fs";
import { join, resolve } from "node:path";
import { tmpdir } from "node:os";
import { PNG } from "pngjs";
import { PipelineController, pipeline, type Author } from "../src/pipeline.js";
import { execute, type Runner } from "../src/process-runner.js";
import { charge, type Stage, type Counts } from "../src/edit-loop.js";
import { check } from "../src/check-validator.js";
import { verify } from "../src/post-verify.js";
const job = () => mkdtempSync(join(tmpdir(), "genai test "));
const prompt = "Video nhật thực với ba cảnh.".padEnd(50, " ");
const png = PNG.sync.write(new PNG({ width: 2, height: 2 }));
const read = (file: string) => JSON.parse(readFileSync(file, "utf8"));
test("runner keeps argument boundaries, separate streams, signals and limits", () => {
  const cwd = job();
  const r = execute(
    process.execPath,
    [
      "-e",
      'process.stdout.write(process.argv[1]);process.stderr.write("warning");process.exitCode=2',
      "a & b",
    ],
    cwd,
  );
  assert.deepEqual(r, { status: 2, stdout: "a & b", stderr: "warning" });
  assert.throws(() => execute("missing-command-2143", [], cwd));
  assert.throws(() =>
    execute(process.execPath, ["-e", "setTimeout(()=>{},5000)"], cwd, 50),
  );
  assert.throws(() =>
    execute(
      process.execPath,
      ["-e", 'console.log("a".repeat(10000))'],
      cwd,
      3000,
      100,
    ),
  );
  const terminate = () =>
    execute(process.execPath, ["-e", "process.kill(process.pid)"], cwd);
  // Windows reports TerminateProcess as an exit status, without a POSIX signal.
  if (process.platform === "win32") assert.notEqual(terminate().status, 0);
  else assert.throws(terminate);
});
test("check rejects broken JSON, process errors and inconsistent reports", () => {
  assert.throws(() =>
    check(".", () => {
      throw Error("spawn failed");
    }),
  );
  for (const stdout of [
    "oops",
    "{}",
    '{"errors":0,"warnings":[],"ok":true,"issues":[]}',
  ])
    assert.throws(() => check(".", () => ({ status: 0, stdout, stderr: "" })));
});
test("interleaved counters and last allowed edit", () => {
  for (const stages of ["CCCSSRR", "CCSSRR", "CCCCCS", "CCCCCSSSRRR"]) {
    let c: Counts = { Check: 0, Snapshot: 0, Review: 0 };
    for (const k of stages)
      c = charge(
        c,
        ({ C: "Check", S: "Snapshot", R: "Review" } as Record<string, Stage>)[
          k
        ],
      );
    assert.equal(c.Check, stages.split("C").length - 1);
    assert.equal(c.Snapshot, stages.split("S").length - 1);
    assert.equal(c.Review, stages.split("R").length - 1);
  }
});
type Options = {
  errors?: number;
  miss?: boolean;
  reject?: boolean;
  invalidated?: boolean;
  failRender?: boolean;
  snapshotFailures?: number;
  broken?: boolean;
  corrupt?: boolean;
  failVerify?: boolean;
  tamper?: string;
};
async function trial(o: Options = {}) {
  const dir = job();
  let checks = 0,
    shots = 0,
    reviews = 0,
    renders = 0;
  const runner: Runner = (exe, args, cwd) => {
    const response = (obj: unknown, status = 0) => ({
      stdout: JSON.stringify(obj),
      stderr: "diagnostics",
      status,
    });
    if (exe === "ffprobe" && args[0] !== "-version")
      return response({
        streams: [
          {
            codec_type: "video",
            codec_name: "h264",
            width: 1920,
            height: 1080,
            avg_frame_rate: "30/1",
          },
        ],
        format: { duration: "18", size: o.failVerify ? "100000" : "420000" },
      });
    if (args[1] === "check") {
      checks++;
      const bad = checks <= (o.errors ?? 0) || (o.invalidated && checks === 2);
      return response(
        {
          ok: !bad,
          errors: bad ? 1 : 0,
          warnings: 1,
          issues: bad
            ? [{ code: checks === 1 ? "overflow" : "contrast", scene: 1 }]
            : [],
        },
        bad ? 1 : 0,
      );
    }
    if (args[1] === "snapshot") {
      shots++;
      if (shots <= (o.snapshotFailures ?? 0)) return response({}, 1);
      if (o.broken) return response({ files: [], times: [1] });
      const folder = join(cwd, args[4]);
      mkdirSync(folder);
      const times = args.includes("--times")
        ? args.at(-1)!.split(",").map(Number)
        : o.miss
          ? [1, 2, 15]
          : [1, 9, 15];
      const sheet = join(folder, "sheet.png"),
        files = times.map((t) => join(folder, "t" + t + "_00s.png"));
      for (const f of [sheet, ...files])
        writeFileSync(f, o.corrupt ? png.subarray(0, 8) : png);
      return response({ sheet, files, times });
    }
    if (args[1] === "render") {
      renders++;
      if (o.failRender) return response({}, 1);
      writeFileSync(join(cwd, "output.mp4"), "stub");
    }
    return response({});
  };
  const author: Author = {
    async draft(p, previous, defect) {
      assert.equal(p, prompt);
      const draft = previous ?? {
        narrative: "Eclipse",
        concepts: ["eclipse"],
        verbs: ["explain"],
        css: "h1{width:120%;color:#444}",
        scenes: [1, 2, 3].map((i) => ({
          visual: "sky",
          textOverlay: "Title " + i,
          duration: 6,
          art: "",
          motion: [
            ["h1", { x: 12 }, 0] as [string, Record<string, unknown>, number],
          ],
        })),
      };
      if (previous) {
        if (Array.isArray(defect))
          draft.css =
            "h1{width:" +
            (95 - checks) +
            "%;color:" +
            (checks > 1 ? "white" : "#444") +
            "}";
        else draft.narrative = "Explain the eclipse";
      }
      return { draft, note: "Correct layout or narrative" };
    },
    async inspect(_, folder, revision) {
      reviews++;
      const pass = !(o.reject && reviews === 1);
      const { times } = read(join(folder, "snapshot.json"));
      return {
        revision,
        missingConcepts: pass ? [] : ["explain"],
        mandatoryContentPassed: pass,
        evidence: [1, 2, 3].map((scene) => ({
          scene,
          t: times.find((t: number) => Math.floor(t / 6) === scene - 1),
          finding: "overlay",
          pass,
        })),
      };
    },
  };
  const controller = new PipelineController(author, runner);
  async function staleApproval(target: string) {
    pipeline(dir, "start", prompt, runner);
    const { draft } = await author.draft(prompt);
    writeFileSync(join(dir, "draft.json"), JSON.stringify(draft));
    pipeline(dir, "preview", "", runner);
    const { dir: folder, revision } = read(join(dir, "state.json"));
    const evidence = await author.inspect(prompt, folder, revision);
    const file = join(dir, "review-input.json");
    writeFileSync(file, JSON.stringify(evidence));
    pipeline(dir, "review", file, runner);
    writeFileSync(join(folder, target), "changed after approval");
    assert.throws(() => pipeline(dir, "render", "", runner), /stale|approval/);
    return { success: false as const, error: "stale" };
  }
  const outcome = o.tamper
    ? await staleApproval(o.tamper)
    : await controller.execute(prompt, dir);
  const state = existsSync(join(dir, "state.json"))
    ? read(join(dir, "state.json"))
    : null;
  return { dir, state, outcome, checks, shots, reviews, renders };
}
test("changed evidence or approval blocks the renderer", async () => {
  for (const tamper of [
    "index.html",
    "snapshot/sheet.png",
    "review.json",
    "check.json",
  ]) {
    assert.equal((await trial({ tamper })).renders, 0);
  }
});
test("50-character prompt → verified output with exact metadata", async () => {
  const a = await trial();
  assert.equal(prompt.length, 50);
  assert.ok(a.outcome.success, JSON.stringify(a.outcome));
  assert.ok(existsSync(a.outcome.outputPath));
  assert.deepEqual(read(join(a.state.dir, "verify.json")), {
    duration_s: 18,
    resolution: "1920×1080",
    fps: 30,
    file_size_bytes: 420000,
    review_score: 90,
    exit_code: 0,
  });
});
test("Check correction 5 succeeds, persistent sixth error halts", async () => {
  for (const errors of [3, 5, 6]) {
    const a = await trial({ errors });
    assert.equal(a.state.used.Check, Math.min(errors, 5));
    assert.equal(a.outcome.success, errors < 6);
    assert.equal(a.renders, Number(errors < 6));
    assert.ok(
      readFileSync(join(a.dir, "edit-log.md"), "utf8").includes("overflow"),
    );
    const html = readFileSync(join(a.state.dir, "index.html"), "utf8");
    assert.match(html, /color:white/);
    assert.ok(html.includes("Title 1"));
  }
});
test("Snapshot retry is separate from correction, malformed reports stop", async () => {
  for (const n of [1, 2]) {
    const a = await trial({ snapshotFailures: n });
    assert.equal(a.shots, 2);
    assert.equal(a.outcome.success, n === 1);
    if (n === 1) assert.equal(a.state.used.Snapshot, 0);
  }
  assert.equal((await trial({ broken: true })).renders, 0);
  assert.equal((await trial({ corrupt: true })).renders, 0);
});
test("coverage reruns sampling only, then rejects stale QA after narrative change", async () => {
  const a = await trial({ miss: true });
  assert.ok(a.outcome.success);
  assert.deepEqual([a.shots, a.checks, a.state.used.Snapshot], [2, 1, 1]);
  const b = await trial({ reject: true, invalidated: true });
  assert.ok(b.outcome.success);
  assert.deepEqual([b.checks, b.shots, b.reviews, b.renders], [3, 2, 2, 1]);
  assert.ok(
    readFileSync(join(b.state.dir, "script.md"), "utf8").includes(
      "Explain the eclipse",
    ),
  );
  assert.deepEqual(b.state.used, { Check: 1, Review: 1, Snapshot: 0 });
});
test("Render error or bad verification never delivers, never retries", async () => {
  for (const opts of [{ failRender: true }, { failVerify: true }]) {
    const a = await trial(opts);
    assert.equal(a.renders, 1);
    assert.equal(a.outcome.success, false);
    assert.equal(a.state.phase, "halt");
    assert.ok(!existsSync(join(a.state.dir, "verify.json")));
    assert.throws(() => pipeline(a.dir, "render", ""));
  }
  for (const rate of ["30/0", "N/A", "0/0"]) {
    assert.throws(() =>
      verify(".", 18, 100, () => ({
        status: 0,
        stderr: "",
        stdout: JSON.stringify({
          streams: [
            {
              codec_type: "video",
              codec_name: "h264",
              avg_frame_rate: rate,
              width: 1920,
              height: 1080,
            },
          ],
          format: { duration: 18, size: 300000 },
        }),
      })),
    );
  }
});
