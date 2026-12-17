import { readFileSync, realpathSync } from "node:fs";
import { PNG } from "pngjs";
import { join, dirname, resolve } from "node:path";
import { ensure } from "./script-generator.js";
import type { Board } from "./storyboard-builder.js";
import { gm, json, run } from "./process-runner.js";
export function missing(board: Board, times: number[]) {
  return board.entries
    .filter((e) => !times.some((t) => t >= e.startTime && t < e.endTime))
    .map((e) => e.index);
}
export function snapshot(
  cwd: string,
  board: Board,
  extra: number[] = [],
  runner = run,
) {
  for (let i = 0; i < 2; i++) {
    const dir = i ? "snapshot-retry" : "snapshot";
    const r = gm(
      cwd,
      [
        "snapshot",
        "index.html",
        "-o",
        dir,
        "--json",
        ...(extra.length ? ["--times", extra.join(",")] : []),
      ],
      runner,
    );
    if (r.status) {
      console.error(r);
      continue;
    }
    const { files, times, sheet } = json(r) as {
      files: string[];
      times: number[];
      sheet: string;
    };
    ensure(
      Array.isArray(files) &&
        Array.isArray(times) &&
        files.length === times.length &&
        times.every(Number.isFinite),
      "Invalid snapshot arrays",
    );
    const root = realpathSync(join(cwd, dir));
    ensure(resolve(cwd, sheet) === join(root, "sheet.png"), "Invalid sheet");
    for (const f of [sheet, ...files]) {
      const file = realpathSync(resolve(cwd, f));
      ensure(
        dirname(file) === root && file.endsWith(".png"),
        "Invalid PNG path " + f,
      );
      ensure(
        PNG.sync.read(readFileSync(file)).data.length > 0,
        "Invalid PNG " + f,
      );
    }
    return { files, times, sheet, missing: missing(board, times) };
  }
  throw Error("Snapshot failed twice");
}
