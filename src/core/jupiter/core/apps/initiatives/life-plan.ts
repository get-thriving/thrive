import type {
  Initiative,
  InitiativeFindResultEntry,
} from "@jupiter/webapi-client";

import { sortInitiativesNaturally } from "#/core/apps/initiatives/root";

/** Initiatives by where the life plan shows them. */
export interface InitiativesInLifePlan {
  byGoal: Map<string, InitiativeFindResultEntry[]>;
  /** Those with no goal, or with one that is not shown. */
  byAspect: Map<string, InitiativeFindResultEntry[]>;
}

/** Put initiatives under their goal, if it is one that is shown, or their aspect. */
export function placeInLifePlan(
  entries: InitiativeFindResultEntry[],
  shownGoalRefIds: Set<string>,
): InitiativesInLifePlan {
  const sorted = sortInitiativesNaturally(entries);
  const goalOf = ({ goal_ref_id: goal }: Initiative) =>
    goal && shownGoalRefIds.has(goal) ? goal : null;
  return {
    byGoal: groupBy(
      sorted.filter(({ initiative }) => goalOf(initiative) !== null),
      (initiative) => initiative.goal_ref_id!,
    ),
    byAspect: groupBy(
      sorted.filter(({ initiative }) => goalOf(initiative) === null),
      (initiative) => initiative.aspect_ref_id,
    ),
  };
}

function groupBy(
  entries: InitiativeFindResultEntry[],
  keyOf: (initiative: Initiative) => string,
): Map<string, InitiativeFindResultEntry[]> {
  const groups = new Map<string, InitiativeFindResultEntry[]>();
  for (const entry of entries) {
    const key = keyOf(entry.initiative);
    groups.set(key, [...(groups.get(key) ?? []), entry]);
  }
  return groups;
}
