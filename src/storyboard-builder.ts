import { ensure, type Script } from "./script-generator.js";

// Cap precision to discard binary noise from decimal operations.
export function normalize(raw: number[]) {
  const scale =
    10 **
    Math.min(
      12,
      Math.max(
        0,
        ...raw.map((x) => {
          const [v, e] = String(x).split("e");
          return (v.split(".")[1]?.length ?? 0) - Number(e ?? 0);
        }),
      ),
    );
  const input = raw.map((d) => Math.round(d * scale));
  ensure(
    Number.isSafeInteger(30 * scale) && input.every(Number.isSafeInteger),
    "Unsupported duration precision",
  );
  const ticks = input.map((d) => Math.min(15 * scale, Math.max(scale, d)));
  const order = ticks
    .map((_, i) => i)
    .sort(
      (a, b) => Number(ticks[a] !== input[a]) - Number(ticks[b] !== input[b]),
    );
  let delta = input.reduce((s, x, i) => s + x - ticks[i], 0);
  const changes: string[] = [];
  ticks.forEach((d, i) => {
    if (d !== input[i])
      changes.push("Clamp scene " + (i + 1) + " to " + d / scale);
  });
  for (const i of order) {
    if (!delta) break;
    const shift = Math.max(
      scale - ticks[i],
      Math.min(delta, 15 * scale - ticks[i]),
    );
    ticks[i] += shift;
    delta -= shift;
    if (shift) changes.push("Adjust scene " + (i + 1) + " by " + shift / scale);
  }
  ensure(!delta, "Infeasible storyboard duration");
  return { ticks, scale, changes };
}
export function buildStoryboard(script: Script) {
  const { ticks, scale, changes } = normalize(
    script.scenes.map((s) => s.duration),
  );
  let end = 0;
  const entries = script.scenes.map((s, i) => {
    const startTime = end / scale;
    end += ticks[i];
    return {
      ...s,
      startTime,
      endTime: end / scale,
      duration: ticks[i] / scale,
    };
  });
  ensure(
    Math.abs(end / scale - script.totalDuration) < 1e-9,
    "Storyboard drift",
  );
  return { entries, totalDuration: end / scale, changes };
}
export type Board = ReturnType<typeof buildStoryboard>;
export function storyboardMarkdown(b: Board) {
  const cell = (s: string) =>
    s.replaceAll("|", "&#124;").replaceAll("\n", "<br>");
  return [
    "# Storyboard",
    "",
    ...b.changes,
    "",
    "|Scene|Start|End|Duration|Visual|Overlay|",
    "|---|---|---|---|---|---|",
    ...b.entries.map(
      (e) =>
        "|" +
        [
          e.index,
          e.startTime,
          e.endTime,
          e.duration,
          cell(e.visual),
          cell(e.textOverlay),
        ].join("|") +
        "|",
    ),
    "",
    "Total duration: " + b.totalDuration + " s",
  ].join("\n");
}
