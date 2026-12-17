import { spawnSync } from "node:child_process";
import { createRequire } from "node:module";
import { dirname, join } from "node:path";
const pkg = createRequire(import.meta.url).resolve("givemotion/package.json");
export const version = createRequire(import.meta.url)(pkg).version;
export type Runner = (
  exe: string,
  args: string[],
  cwd: string,
) => { status: number; stdout: string; stderr: string };
export function execute(
  exe: string,
  args: string[],
  cwd: string,
  timeout = 600000,
  maxBuffer = 16 * 1024 * 1024,
) {
  const r = spawnSync(exe, args, {
    cwd,
    shell: false,
    encoding: "utf8",
    timeout,
    maxBuffer,
  });
  if (r.error || r.signal || r.status === null)
    throw Error([exe, r.error, r.signal, r.stdout, r.stderr].join(" "));
  return { status: r.status, stdout: r.stdout, stderr: r.stderr };
}
export const run: Runner = execute;
export function gm(cwd: string, args: string[], runner = run) {
  return runner(
    process.execPath,
    [join(dirname(pkg), "src/cli.js"), ...args],
    cwd,
  );
}
export function json(r: ReturnType<Runner>) {
  try {
    return JSON.parse(r.stdout);
  } catch {
    throw Error("Invalid JSON " + r.stdout + " " + r.stderr);
  }
}
