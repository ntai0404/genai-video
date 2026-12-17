import { ensure, nonempty } from "./script-generator.js";
export type Evidence = {
  scene: number;
  t: number;
  finding: string;
  pass: boolean;
};
export type Review = {
  revision: string;
  missingConcepts: string[];
  mandatoryContentPassed: boolean;
  evidence: Evidence[];
};
export function score(
  w: number,
  covered: boolean,
  sum: number,
  total: number,
  full: boolean,
) {
  return {
    warnings: w === 0 ? 30 : w <= 5 ? 20 : w <= 10 ? 10 : 0,
    snapshotCoverage: covered ? 30 : 0,
    timingAccuracy: Math.abs(sum - total) <= 0.100000001 ? 20 : 0,
    promptFidelity: full ? 20 : 10,
  };
}
export function review(
  input: Review,
  revision: string,
  w: number,
  frameTimes: number[][],
  timing: { sum: number; total: number },
) {
  ensure(revision === input.revision, "Stale review");
  ensure(
    frameTimes.every((ts, i) =>
      input.evidence.some(
        (e) =>
          e.scene === i + 1 &&
          ts.includes(e.t) &&
          nonempty(e.finding) &&
          typeof e.pass === "boolean",
      ),
    ),
    "Inspect each scene first",
  );
  const breakdown = score(
    w,
    true,
    timing.sum,
    timing.total,
    !input.missingConcepts.length,
  );
  const reviewScore = Object.values(breakdown).reduce((a, b) => a + b);
  const decision =
    reviewScore >= 75 &&
    input.mandatoryContentPassed === true &&
    input.evidence.every((e) => e.pass === true)
      ? "render"
      : "edit";
  return { ...input, breakdown, reviewScore, decision };
}
