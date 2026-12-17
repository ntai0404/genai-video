import { gm, run, version } from "./process-runner.js";
export function dependencies(
  cwd: string,
  runner = run,
  node = process.versions.node,
  cli = version,
) {
  const missing: string[] = [];
  if (Number(node.split(".")[0]) < 20) missing.push("Node.js 20+");
  if (cli !== "0.1.9") missing.push("GiveMotion 0.1.9");
  for (const [name, probe] of [
    ["Chrome/FFmpeg", () => gm(cwd, ["doctor"], runner)],
    ["ffprobe", () => runner("ffprobe", ["-version"], cwd)],
  ] as const) {
    try {
      const r = probe();
      if (r.status) missing.push(name + " " + r.stdout + r.stderr);
    } catch (e) {
      missing.push(name + " " + e);
    }
  }
  if (missing.length) throw Error("Dependencies: " + missing.join(", "));
}
