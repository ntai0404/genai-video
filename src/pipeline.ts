import {
  mkdirSync,
  existsSync,
  readFileSync,
  writeFileSync,
  appendFileSync,
  mkdtempSync,
} from "node:fs";
import { join, resolve } from "node:path";
import { createHash } from "node:crypto";
import {
  generateScript,
  validatePrompt,
  ensure,
  writeScript,
  intent,
  type Draft,
} from "./script-generator.js";
import { buildStoryboard, storyboardMarkdown } from "./storyboard-builder.js";
import { generateSource, inspect } from "./source-generator.js";
import { check } from "./check-validator.js";
import { dependencies } from "./deps.js";
import { snapshot } from "./snapshot-preview.js";
import { review } from "./review-qa.js";
import { charge, limits, type Stage, type Counts } from "./edit-loop.js";
import { render } from "./renderer.js";
import { verify } from "./post-verify.js";
import { run } from "./process-runner.js";

const read = (f: string) => readFileSync(f, "utf8");
const load = (f: string) => JSON.parse(read(f));
const save = (f: string, v: unknown) =>
  writeFileSync(f, JSON.stringify(v, null, 2));
function fingerprint(files: string[]) {
  const h = createHash("sha256");
  files.forEach((f) =>
    h.update(createHash("sha256").update(readFileSync(f)).digest()),
  );
  return h.digest("hex");
}
export function pipeline(job: string, cmd: string, arg: string, runner = run) {
  job = resolve(job);
  const path = (name: string) => join(job, name);
  const promptFile = path("prompt.txt"),
    draftFile = path("draft.json"),
    stateFile = path("state.json");
  if (cmd === "start") {
    validatePrompt(arg);
    mkdirSync(job, { recursive: true });
    writeFileSync(promptFile, arg, { flag: "wx" });
    return { job, next: "Author draft.json from prompt.txt, then preview" };
  }
  const prompt = read(promptFile);
  validatePrompt(prompt);
  const prev = existsSync(stateFile) ? load(stateFile) : null;
  const log = (s: string) =>
    appendFileSync(
      path("edit-log.md"),
      new Date().toISOString() + " " + s + "\n\n",
    );
  let used: Counts = prev?.used ?? { Check: 0, Snapshot: 0, Review: 0 };
  if (cmd === "preview" || cmd === "edit") {
    ensure(
      !prev || prev.phase === "edit",
      "Current job is not awaiting a correction",
    );
    ensure(
      cmd === (prev ? "edit" : "preview"),
      "Use edit or preview as appropriate",
    );
    const draft: Draft = load(draftFile);
    const script = generateScript(prompt, draft);

    const input = fingerprint([promptFile, draftFile]);
    const sampling = prev?.stage === "Snapshot" && prev.input === input;
    if (prev) {
      ensure(
        arg.trim() && (input !== prev.input || sampling),
        "Provide a targeted change and correction note",
      );
      used = charge(used, prev.stage);
      log(
        JSON.stringify({
          stage: prev.stage,
          defect: prev.defect,
          change: arg,
          used,
        }),
      );
    }
    const dir = mkdtempSync(path("revision-"));
    const file = (n: string) => join(dir, n);
    writeScript(script, dir);
    const board = buildStoryboard(script);
    board.changes.forEach(log);
    writeFileSync(file("storyboard.md"), storyboardMarkdown(board));
    const html = generateSource(board, draft);
    writeFileSync(file("index.html"), html);
    const state = { dir, input, used };
    function edit(stage: Stage, defect: unknown, extra = {}) {
      const phase = used[stage] >= limits[stage] ? "halt" : "edit";
      save(stateFile, { ...state, phase, stage, defect, ...extra });
      log(JSON.stringify({ stage, defect, phase, used }));
      ensure(
        phase === "edit",
        "Unresolved " + stage + " defects " + JSON.stringify(defect),
      );
      return { phase, stage, defect };
    }
    dependencies(dir, runner);
    const reuse =
      sampling &&
      read(join(prev.dir, "index.html")) === html &&
      prev.checkHash === fingerprint([join(prev.dir, "check.json")]);
    const report = reuse
      ? load(join(prev.dir, "check.json"))
      : check(dir, runner);
    save(file("check.json"), report);
    if (!report.ok) return edit("Check", report.issues);
    const shots = snapshot(dir, board, sampling ? prev.times : [], runner);
    save(file("snapshot.json"), shots);
    if (shots.missing.length) {
      const times = [
        ...shots.times,
        ...board.entries
          .filter((e) => shots.missing.includes(e.index))
          .map((e) => (e.startTime + e.endTime) / 2),
      ];
      return edit("Snapshot", shots.missing, {
        times: times.sort((a, b) => a - b),
        checkHash: fingerprint([file("check.json")]),
      });
    }
    const frameTimes = board.entries.map((e) =>
      shots.times.filter((t) => t >= e.startTime && t < e.endTime),
    );
    const files = [
      "index.html",
      "script.md",
      "storyboard.md",
      "check.json",
      "snapshot.json",
    ]
      .map(file)
      .concat(shots.sheet, shots.files);
    const revision = fingerprint(files);
    save(stateFile, { ...state, phase: "review", revision, frameTimes, files });
    if (prev) log("Rechecked " + prev.stage + " → visual review " + revision);
    return {
      phase: "review",
      revision,
      frameTimes,
      sheet: shots.sheet,
      warnings: report.warnings,
      dir,
    };
  }
  ensure(
    prev &&
      prev.input === fingerprint([promptFile, draftFile]) &&
      prev.revision === fingerprint(prev.files),
    "Missing or stale evidence",
  );
  const file = (n: string) => join(prev.dir, n);
  const board = buildStoryboard(generateScript(prompt, load(draftFile)));
  if (cmd === "review") {
    ensure(prev.phase === "review", "Not awaiting review");
    const assessment = load(arg);
    const concepts = intent(load(draftFile));
    ensure(
      Array.isArray(assessment.missingConcepts) &&
        assessment.missingConcepts.every((s: string) => concepts.includes(s)),
      "Unknown prompt concept",
    );
    const result = review(
      assessment,
      prev.revision,
      load(file("check.json")).warnings,
      prev.frameTimes,
      inspect(read(file("index.html")), board),
    );
    save(file("review.json"), result);
    const phase =
      result.decision === "render"
        ? "approved"
        : used.Review >= limits.Review
          ? "halt"
          : "edit";
    save(stateFile, {
      ...prev,
      phase,
      stage: "Review",
      defect: result.decision === "edit" ? result : undefined,
      approval: fingerprint([file("review.json")]),
    });
    log(JSON.stringify({ phase, used, result }));
    ensure(phase !== "halt", "Review exhausted");
    return { phase, score: result.reviewScore };
  }
  ensure(
    cmd === "render" &&
      prev.phase === "approved" &&
      prev.approval === fingerprint([file("review.json")]),
    "Require current review approval",
  );
  save(stateFile, { ...prev, phase: "rendering" });
  try {
    const outputPath = render(prev.dir, runner);
    const metrics = verify(
      prev.dir,
      board.totalDuration,
      load(file("review.json")).reviewScore,
      runner,
    );
    save(file("verify.json"), metrics);
    save(stateFile, { ...prev, phase: "done", outputPath });
    return { success: true, outputPath, metrics, used };
  } catch (e) {
    log(String(e));
    save(stateFile, { ...prev, phase: "halt", error: String(e) });
    throw e;
  }
}

export interface Author {
  draft(
    prompt: string,
    previous?: Draft,
    defect?: unknown,
  ): Promise<{ draft: Draft; note: string }>;
  inspect(
    prompt: string,
    dir: string,
    revision: string,
  ): Promise<import("./review-qa.js").Review>;
}
export type PipelineResult =
  | {
      success: true;
      outputPath: string;
      metrics: ReturnType<typeof verify>;
      used: Counts;
    }
  | { success: false; error: string };
export class PipelineController {
  constructor(
    private agent: Author,
    private runner = run,
  ) {}
  async execute(prompt: string, outputDir: string): Promise<PipelineResult> {
    const next = (cmd: string, arg = "") =>
      pipeline(outputDir, cmd, arg, this.runner);
    try {
      next("start", prompt);
      const draftPath = join(outputDir, "draft.json");
      let authored = await this.agent.draft(prompt);
      save(draftPath, authored.draft);
      next("preview");
      for (;;) {
        const state = load(join(outputDir, "state.json"));
        if (state.phase === "edit") {
          if (state.stage === "Snapshot") {
            next("edit", "Resample missing scenes at their midpoints");
          } else {
            authored = await this.agent.draft(
              prompt,
              load(draftPath),
              state.defect,
            );
            save(draftPath, authored.draft);
            next("edit", authored.note);
          }
        } else if (state.phase === "review") {
          const evidencePath = join(state.dir, "evidence.json");
          save(
            evidencePath,
            await this.agent.inspect(prompt, state.dir, state.revision),
          );
          next("review", evidencePath);
        } else if (state.phase === "approved") {
          const result = next("render");
          if (
            "success" in result &&
            result.outputPath &&
            result.metrics &&
            result.used
          ) {
            return {
              success: true,
              outputPath: result.outputPath,
              metrics: result.metrics,
              used: result.used,
            };
          }
          throw Error("No verified output");
        } else throw Error("Unexpected state " + state.phase);
      }
    } catch (e) {
      return { success: false, error: String(e) };
    }
  }
}
