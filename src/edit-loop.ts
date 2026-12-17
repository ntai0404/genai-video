import { ensure } from "./script-generator.js";
export const limits = { Check: 5, Snapshot: 3, Review: 3 };
export type Stage = keyof typeof limits;
export type Counts = Record<Stage, number>;
export function charge(used: Counts, stage: Stage) {
  ensure(
    used[stage] < limits[stage] &&
      Object.values(used).reduce((a, b) => a + b) < 11,
    "Unresolved defects: " + stage + " budget exhausted",
  );
  return { ...used, [stage]: used[stage] + 1 };
}
