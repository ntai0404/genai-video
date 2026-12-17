import { resolve } from "node:path";
import { pipeline } from "./pipeline.js";
const [cmd, dir, ...args] = process.argv.slice(2);
try {
  if (!dir || !["start", "preview", "edit", "review", "render"].includes(cmd))
    throw Error(
      "video start|preview|edit|review|render JOB [prompt|note|evidence.json]",
    );
  const result = pipeline(resolve(dir), cmd, args.join(" "));
  console.log(JSON.stringify(result, null, 2));
  if ("phase" in result && result.phase === "edit") process.exitCode = 2;
} catch (e) {
  console.error(String(e));
  process.exitCode = 1;
}
