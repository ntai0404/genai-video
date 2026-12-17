import { gm, json, run } from "./process-runner.js";
export function check(cwd: string, runner = run) {
  const r = gm(cwd, ["check", "index.html", "--json"], runner),
    p = json(r);
  if (
    Array.isArray(p.issues) &&
    [p.errors, p.warnings].every((x) => Number.isInteger(x) && x >= 0)
  ) {
    if (!r.status && p.ok === true && !p.errors)
      return { ...p, passedAt: new Date().toISOString() };
    if (r.status === 1 && p.ok === false && p.errors > 0 && p.issues.length)
      return p;
  }
  throw Error("Check failed " + JSON.stringify(r));
}
