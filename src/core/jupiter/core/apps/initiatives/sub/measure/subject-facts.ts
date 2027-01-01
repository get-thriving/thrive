/**
 * What there is to know about a metric, smart list, big plan, habit or chore when
 * setting its target in an initiative.
 */
import type {
  ADate,
  BigPlan,
  Chore,
  Habit,
  InitiativeMeasureEntry,
  Metric,
  MetricEntry,
  RecurringTaskPeriod,
  SmartList,
  SmartListItem,
} from "@jupiter/webapi-client";
import { MetricDirection, NamedEntityTag } from "@jupiter/webapi-client";

import type { InitiativeSubjectTag } from "#/core/apps/initiatives/sub/measure/subject";

interface FactsCommon {
  refId: string;
  name: string;
}

export interface MetricFacts extends FactsCommon {
  tag: NamedEntityTag.METRIC;
  direction: MetricDirection;
  /** What it starts from, if it has an entry. */
  startValue: number | null;
}

export interface SmartListFacts extends FactsCommon {
  tag: NamedEntityTag.SMART_LIST;
  done: number;
  all: number;
}

export interface BigPlanFacts extends FactsCommon {
  tag: NamedEntityTag.BIG_PLAN;
  dueDate: ADate | null;
}

export interface RecurringFacts extends FactsCommon {
  tag: NamedEntityTag.HABIT | NamedEntityTag.CHORE;
  period: RecurringTaskPeriod;
  /** How many times in each period. */
  repeats: number;
}

export type InitiativeSubjectFacts =
  MetricFacts | SmartListFacts | BigPlanFacts | RecurringFacts;

/** The facts of a metric, which starts from its last entry by the start, or the first after. */
export function metricFacts(
  metric: Metric,
  entries: MetricEntry[],
  start: ADate,
): MetricFacts {
  const inOrder = [...entries].sort((a, b) =>
    a.collection_time.localeCompare(b.collection_time),
  );
  const before = inOrder.filter((entry) => entry.collection_time <= start);
  return {
    tag: NamedEntityTag.METRIC,
    refId: metric.ref_id,
    name: metric.name,
    direction: metric.metric_direction,
    startValue: (before[before.length - 1] ?? inOrder[0])?.value ?? null,
  };
}

export function smartListFacts(
  smartList: SmartList,
  items: SmartListItem[],
): SmartListFacts {
  return {
    tag: NamedEntityTag.SMART_LIST,
    refId: smartList.ref_id,
    name: smartList.name,
    done: items.filter((item) => item.is_done).length,
    all: items.length,
  };
}

export function bigPlanFacts(bigPlan: BigPlan): BigPlanFacts {
  return {
    tag: NamedEntityTag.BIG_PLAN,
    refId: bigPlan.ref_id,
    name: bigPlan.name,
    dueDate: bigPlan.due_date ?? null,
  };
}

export function habitFacts(habit: Habit): RecurringFacts {
  return {
    tag: NamedEntityTag.HABIT,
    refId: habit.ref_id,
    name: habit.name,
    period: habit.gen_params.period,
    repeats: habit.repeats_in_period_count ?? 1,
  };
}

export function choreFacts(chore: Chore): RecurringFacts {
  return {
    tag: NamedEntityTag.CHORE,
    refId: chore.ref_id,
    name: chore.name,
    period: chore.gen_params.period,
    repeats: 1,
  };
}

/** The facts of what an outcome or effort is of, or null when it can't be seen. */
export function measureEntryFacts(
  entry: InitiativeMeasureEntry,
): InitiativeSubjectFacts | null {
  const { progress } = entry;
  if (entry.metric) {
    return {
      ...metricFacts(entry.metric, [], ""),
      startValue: progress?.start_value ?? null,
    };
  }
  if (entry.smart_list) {
    return {
      ...smartListFacts(entry.smart_list, []),
      done: progress?.done_cnt ?? 0,
      all: progress?.total_cnt ?? 0,
    };
  }
  if (entry.big_plan) {
    return bigPlanFacts(entry.big_plan);
  }
  if (entry.habit) {
    return habitFacts(entry.habit);
  }
  return entry.chore ? choreFacts(entry.chore) : null;
}

/** Whether what is known is of a habit or chore. */
export function isRecurringFacts(
  facts: InitiativeSubjectFacts,
): facts is RecurringFacts {
  const tag: InitiativeSubjectTag = facts.tag;
  return tag === NamedEntityTag.HABIT || tag === NamedEntityTag.CHORE;
}
