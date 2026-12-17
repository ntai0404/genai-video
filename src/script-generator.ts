import { writeFileSync } from "node:fs";
import { join } from "node:path";
export class ValidationError extends Error {}
export type Scene = {
  duration: number;
  visual: string;
  textOverlay: string;
  art: string;
  motion: [string, Record<string, unknown>, number, ("to" | "from")?][];
};
export type Draft = {
  narrative: string;
  concepts: string[];
  verbs?: string[];
  css: string;
  scenes: Scene[];
};
// The coding agent labels the prompt's subject phrases and actions once.
export const extractKeyNouns = (d: Draft) => d.concepts;
export const extractKeyVerbs = (d: Draft) => d.verbs ?? [];
export function intent(d: Draft) {
  const nouns = extractKeyNouns(d),
    verbs = extractKeyVerbs(d);
  ensure(
    Array.isArray(nouns) &&
      Array.isArray(verbs) &&
      nouns.length &&
      [...nouns, ...verbs].every(nonempty),
    "Invalid prompt concepts",
  );
  return [...new Set([...nouns, ...verbs])];
}
export function ensure(condition: unknown, message: string): asserts condition {
  if (!condition) throw new Error(message);
}
export function validatePrompt(prompt: string) {
  const n = [...prompt].length;
  if (n < 10 || n > 500)
    throw new ValidationError("Prompt length constraint: 10–500 characters");
}
export function nonempty(v: unknown): v is string {
  return typeof v === "string" && v.trim().length > 0;
}
export function generateScript(prompt: string, draft: Draft) {
  validatePrompt(prompt);
  ensure(
    nonempty(draft.narrative) &&
      Array.isArray(draft.concepts) &&
      draft.concepts.length &&
      draft.concepts.every(nonempty),
    "Missing narrative or concepts",
  );
  ensure(
    Array.isArray(draft.scenes) &&
      draft.scenes.length >= 3 &&
      draft.scenes.length <= 10,
    "Expected 3–10 scenes",
  );
  const scenes = draft.scenes.map(({ duration, visual, textOverlay }, i) => {
    ensure(
      Number.isFinite(duration) && nonempty(visual) && nonempty(textOverlay),
      "Invalid scene " + (i + 1),
    );
    return { index: i + 1, duration, visual, textOverlay };
  });
  const totalDuration =
    scenes.reduce((t, s) => t + Math.round(s.duration * 1e12), 0) / 1e12;
  ensure(
    totalDuration >= 15 && totalDuration <= 30,
    "Script must last 15–30 seconds",
  );
  return {
    prompt,
    narrative: draft.narrative,
    concepts: intent(draft),
    scenes,
    totalDuration,
  };
}
export type Script = ReturnType<typeof generateScript>;
export function writeScript(s: Script, dir: string) {
  writeFileSync(join(dir, "script.md"), scriptMarkdown(s), "utf8");
}
export function scriptMarkdown(s: Script) {
  return [
    "# Video Script",
    s.prompt,
    "## Narrative",
    s.narrative,
    "Concepts: " + s.concepts.join(" · "),
    "## Scenes",
    ...s.scenes.map((e) =>
      [
        "### Scene " + e.index,
        "Duration: " + e.duration + " s",
        e.visual,
        e.textOverlay,
      ].join("\n\n"),
    ),
    "## Metadata",
    "Total duration: " +
      s.totalDuration +
      " s · " +
      s.scenes.length +
      " scenes",
  ].join("\n\n");
}
