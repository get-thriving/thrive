import type { Goal, GoalSummary } from "@jupiter/webapi-client";

export function sortGoalsNaturally<T extends Goal | GoalSummary>(
  goals: T[],
): T[] {
  const collator = new Intl.Collator(undefined, {
    numeric: true,
    sensitivity: "base",
  });

  return [...goals].sort((a, b) => {
    return collator.compare(String(a.name), String(b.name));
  });
}

/**
 * A goal's name after those of the goals above it, "Run far / A marathon".
 * It stops at a parent it does not know, and at one it has already seen.
 */
export function computeGoalHierarchicalNameFromRoot(
  goal: GoalSummary,
  goalsByRefId: ReadonlyMap<string, GoalSummary>,
): string {
  const visited = new Set<string>();
  const parts: string[] = [String(goal.name)];

  let current: GoalSummary | undefined = goal;
  while (current?.parent_goal_ref_id) {
    const parentRefId = String(current.parent_goal_ref_id);
    if (visited.has(parentRefId)) {
      break;
    }
    visited.add(parentRefId);
    const parent = goalsByRefId.get(parentRefId);
    if (!parent) {
      break;
    }
    parts.unshift(String(parent.name));
    current = parent;
  }

  return parts.join(" / ");
}
