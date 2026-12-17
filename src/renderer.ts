import { existsSync } from "node:fs";
import { join } from "node:path";
import { gm, run } from "./process-runner.js";
import { ensure } from "./script-generator.js";
export function render(cwd: string, runner = run) {
  const out = join(cwd, "output.mp4");
  ensure(!existsSync(out), "Output already exists");
  const r = gm(cwd, ["render", "index.html", "-o", "output.mp4"], runner);
  ensure(!r.status && existsSync(out), "Render failed " + JSON.stringify(r));
  return out;
}
