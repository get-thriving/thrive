/** What of the initiatives of a user can be added to a time plan. */
import type {
  ChoreFindSuitableForTimePlanResultEntry,
  HabitFindSuitableForTimePlanResultEntry,
  InitiativeFindResultEntry,
  InitiativeMeasureEntry,
  TimePlan,
  TimePlanActivity,
  Workspace,
} from "@jupiter/webapi-client";
import {
  InitiativeProgressState,
  InitiativeStatus,
  NamedEntityTag,
} from "@jupiter/webapi-client";

import { isCompleted } from "#/core/apps/big_plans/status";
import { initiativeRange } from "#/core/apps/initiatives/initiative-range";
import { sortInitiativesNaturally } from "#/core/apps/initiatives/root";
import { initiativeStatusOrder } from "#/core/apps/initiatives/status";
import type { InitiativeSubjectLink } from "#/core/apps/initiatives/sub/measure/subject";
import {
  initiativeSubjectKind,
  parseInitiativeSubject,
} from "#/core/apps/initiatives/sub/measure/subject";
import { timePlanAllowsInboxTasks } from "#/core/apps/time_plans/root";
import { entityLinkStd } from "#/core/common/entity-link";
import { isWorkspaceFeatureAvailable } from "#/core/workspaces/root";

/** The kinds of things in an initiative that are something to do. */
export const PLANNABLE_TAGS = [
  NamedEntityTag.BIG_PLAN,
  NamedEntityTag.HABIT,
  NamedEntityTag.CHORE,
] as const;

export type PlannableTag = (typeof PLANNABLE_TAGS)[number];

export interface PlannableLink extends InitiativeSubjectLink {
  tag: PlannableTag;
}

/** What a link is to, or null when it is not to something a plan can have. */
export function parsePlannable(link: string): PlannableLink | null {
  const subject = parseInitiativeSubject(link);
  const tag = PLANNABLE_TAGS.find((it) => it === subject?.tag);
  return subject === null || tag === undefined
    ? null
    : { tag, refId: subject.refId };
}

/** The kinds a plan can have. Only a daily or a weekly one has habits and chores. */
export function plannableTagsIn(
  timePlan: TimePlan,
  workspace: Workspace,
): PlannableTag[] {
  return PLANNABLE_TAGS.filter(
    (tag) =>
      (tag === NamedEntityTag.BIG_PLAN || timePlanAllowsInboxTasks(timePlan)) &&
      isWorkspaceFeatureAvailable(
        workspace,
        initiativeSubjectKind(tag).feature,
      ),
  );
}

/** The links to the habits and chores that have something to do in a plan. */
export function dueInPlan(
  habits: HabitFindSuitableForTimePlanResultEntry[],
  chores: ChoreFindSuitableForTimePlanResultEntry[],
): string[] {
  return [
    ...habits.map((entry) => ({
      ...entry,
      it: entry.habit,
      tag: NamedEntityTag.HABIT,
    })),
    ...chores.map((entry) => ({
      ...entry,
      it: entry.chore,
      tag: NamedEntityTag.CHORE,
    })),
  ]
    .filter(
      (entry) =>
        !entry.it.suspended &&
        (entry.would_generate_in_time_plan ||
          entry.has_uncompleted_historical_inbox_tasks),
    )
    .map((entry) => entityLinkStd(entry.tag, entry.it.ref_id));
}

/** What a plan can have from one initiative. */
export interface PlannableInitiative {
  entry: InitiativeFindResultEntry;
  /** What can be added, with what is behind first. */
  offered: InitiativeMeasureEntry[];
  /** The names of what the plan has already. */
  planned: string[];
  /** The names of the habits and chores with nothing to do in the plan's period. */
  notDue: string[];
}

interface PlanToFill {
  timePlan: TimePlan;
  activities: TimePlanActivity[];
  tags: PlannableTag[];
  /** What `dueInPlan` gives. */
  due: string[];
}

/**
 * What a plan can have from each initiative that is not finished and goes on at some
 * time in its period. Those in progress come first, and of them those with something
 * behind.
 */
export function plannableFromInitiatives(
  entries: InitiativeFindResultEntry[],
  plan: PlanToFill,
): PlannableInitiative[] {
  const groups = sortInitiativesNaturally(
    entries.filter(({ initiative }) => {
      const range = initiativeRange(initiative);
      return (
        initiative.status !== InitiativeStatus.FINISHED &&
        range.start <= plan.timePlan.end_date &&
        range.end >= plan.timePlan.start_date
      );
    }),
  )
    .map((entry) => plannableFromInitiative(entry, plan))
    .filter(
      (it) => it.offered.length + it.planned.length + it.notDue.length > 0,
    );
  // Sorting keeps the order of those that are equal, so the natural one stays.
  return groups.sort(
    (a, b) =>
      initiativeStatusOrder(a.entry.initiative.status) -
        initiativeStatusOrder(b.entry.initiative.status) ||
      urgencyOfAll(a.offered) - urgencyOfAll(b.offered),
  );
}

function plannableFromInitiative(
  entry: InitiativeFindResultEntry,
  plan: PlanToFill,
): PlannableInitiative {
  const planned = new Set<string>(plan.activities.map((it) => it.target));
  const due = new Set(plan.due);
  const result: PlannableInitiative = {
    entry,
    offered: [],
    planned: [],
    notDue: [],
  };
  for (const measure of entry.measures ?? []) {
    const link = measure.measure.subject;
    const subject = parsePlannable(link);
    const entity = measure.big_plan ?? measure.habit ?? measure.chore;
    if (
      subject === null ||
      !plan.tags.includes(subject.tag) ||
      !entity ||
      entity.archived
    ) {
      continue;
    }
    // A plan that has a stack has everything in it.
    const stack = linkToStackOf(measure);
    if (planned.has(link) || (stack !== null && planned.has(stack))) {
      result.planned.push(entity.name);
    } else if (measure.big_plan) {
      if (!isCompleted(measure.big_plan.status)) {
        result.offered.push(measure);
      }
    } else if (due.has(link)) {
      result.offered.push(measure);
    } else {
      result.notDue.push(entity.name);
    }
  }
  result.offered.sort((a, b) => urgencyOf(a) - urgencyOf(b));
  return result;
}

function linkToStackOf(entry: InitiativeMeasureEntry): string | null {
  if (entry.habit?.stack_ref_id) {
    return entityLinkStd(NamedEntityTag.HABIT_STACK, entry.habit.stack_ref_id);
  }
  if (entry.chore?.stack_ref_id) {
    return entityLinkStd(NamedEntityTag.CHORE_STACK, entry.chore.stack_ref_id);
  }
  return null;
}

function urgencyOf(entry: InitiativeMeasureEntry): number {
  switch (entry.progress?.state) {
    case InitiativeProgressState.MISSED:
    case InitiativeProgressState.BEHIND:
      return 0;
    case InitiativeProgressState.REACHED:
      return 2;
    default:
      return 1;
  }
}

function urgencyOfAll(entries: InitiativeMeasureEntry[]): number {
  return Math.min(2, ...entries.map(urgencyOf));
}
