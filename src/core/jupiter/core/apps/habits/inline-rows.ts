/**
 * The rows of a habit's inline editor (ADR 0029): what each one shows, the
 * fields it posts, and the update it makes of only those fields.
 *
 * Every row is one call of `habit-update`, which changes the habit alone: its
 * inbox tasks catch up at the next sync. The rows whose fields the tasks copy
 * are `SYNCED_HABIT_ROWS`; a change to one leaves the habit waiting to sync.
 */
import type {
  Habit,
  HabitUpdateArgs,
  RecurringTaskDueAtDay,
  RecurringTaskDueAtMonth,
} from "@jupiter/webapi-client";
import {
  Difficulty,
  Eisen,
  HabitRepeatsStrategy,
  RecurringTaskPeriod,
  Schedulability,
} from "@jupiter/webapi-client";
import { z } from "zod";

import {
  parseSkipRule,
  SkipRuleType,
} from "#/core/common/recurring-task-skip-rule";
import {
  noSchedulingParamsUpdateArgs,
  schedulingParamsUpdateArgs,
} from "#/core/common/scheduling-params-form";

export const HABIT_ROWS = [
  "name",
  "key",
  "suspended",
  "life-plan",
  "stack",
  "eisen",
  "difficulty",
  "window",
  "skip-rule",
  "repeats",
  "calendar",
] as const;

export type HabitRow = (typeof HABIT_ROWS)[number];

/** The rows whose fields the habit's inbox tasks are made from. */
export const SYNCED_HABIT_ROWS: ReadonlySet<HabitRow> = new Set<HabitRow>([
  "name",
  "key",
  "eisen",
  "difficulty",
  "window",
  "skip-rule",
  "repeats",
]);

export interface HabitLifePlanValue {
  aspect: string;
  chapter: string | null;
  goal: string | null;
}

/** When in its period a habit's task is actionable from and due at. */
export interface HabitWindowValue {
  actionableFromDay: RecurringTaskDueAtDay | null;
  actionableFromMonth: RecurringTaskDueAtMonth | null;
  dueAtDay: RecurringTaskDueAtDay | null;
  dueAtMonth: RecurringTaskDueAtMonth | null;
}

export interface HabitRepeatsValue {
  strategy: HabitRepeatsStrategy | null;
  count: number | null;
}

export interface HabitCalendarValue {
  schedulability: Schedulability;
  eventDurationMins: number | null;
  eventCount: number | null;
}

/** What each row shows of a habit. */
export function habitRowValues(habit: Habit) {
  return {
    name: habit.name as string,
    key: habit.is_key,
    suspended: habit.suspended,
    lifePlan: {
      aspect: habit.aspect_ref_id,
      chapter: habit.chapter_ref_id ?? null,
      goal: habit.goal_ref_id ?? null,
    } satisfies HabitLifePlanValue,
    stack: habit.stack_ref_id ?? null,
    eisen: habit.gen_params.eisen,
    difficulty: habit.gen_params.difficulty,
    window: {
      actionableFromDay: habit.gen_params.actionable_from_day ?? null,
      actionableFromMonth: habit.gen_params.actionable_from_month ?? null,
      dueAtDay: habit.gen_params.due_at_day ?? null,
      dueAtMonth: habit.gen_params.due_at_month ?? null,
    } satisfies HabitWindowValue,
    skipRule: (habit.gen_params.skip_rule as string | null | undefined) ?? "",
    repeats: {
      strategy: habit.repeats_strategy ?? null,
      count: habit.repeats_in_period_count ?? null,
    } satisfies HabitRepeatsValue,
    calendar: {
      schedulability: habit.scheduling_params.schedulability,
      eventDurationMins: habit.scheduling_params.event_duration_mins ?? null,
      eventCount: habit.scheduling_params.event_count ?? null,
    } satisfies HabitCalendarValue,
  };
}

const numberField = (value: number | null) =>
  value === null ? "" : String(value);

/** The fields each row posts. */
export const habitRowFields = {
  name: (name: string) => ({ name }),
  key: (isKey: boolean) => ({ isKey: isKey ? "true" : "false" }),
  suspended: (suspended: boolean) => ({
    suspended: suspended ? "true" : "false",
  }),
  lifePlan: (value: HabitLifePlanValue) => ({
    aspect: value.aspect,
    chapter: value.chapter ?? "",
    goal: value.goal ?? "",
  }),
  stack: (stack: string | null) => ({ stack: stack ?? "" }),
  eisen: (eisen: Eisen) => ({ eisen }),
  difficulty: (difficulty: Difficulty) => ({ difficulty }),
  window: (value: HabitWindowValue) => ({
    actionableFromDay: numberField(value.actionableFromDay),
    actionableFromMonth: numberField(value.actionableFromMonth),
    dueAtDay: numberField(value.dueAtDay),
    dueAtMonth: numberField(value.dueAtMonth),
  }),
  skipRule: (skipRule: string) => ({ skipRule }),
  repeats: (value: HabitRepeatsValue) => ({
    repeatsStrategy: value.strategy ?? "",
    repeatsInPeriodCount: numberField(value.count),
  }),
  calendar: (value: HabitCalendarValue) => ({
    schedulability: value.schedulability,
    schedulingEventDurationMins: numberField(value.eventDurationMins),
    schedulingEventCount: numberField(value.eventCount),
  }),
};

/** Why a name would be refused, before it is sent. */
export function habitNameProblem(name: string): string | null {
  return name.trim() === "" ? "A habit needs a name" : null;
}

/** Why a skip rule would be refused, before it is sent: as the WebAPI checks. */
export function habitSkipRuleProblem(skipRule: string): string | null {
  const rule = parseSkipRule(skipRule);
  if (rule.type !== SkipRuleType.EVERY) {
    return null;
  }
  if (!(rule.n > 0)) {
    return "Every needs a number of periods above 0";
  }
  if (!(rule.k >= 0 && rule.k < rule.n)) {
    return "The offset must be from 0 to one less than the periods";
  }
  return null;
}

/**
 * Why repeats would be refused, before they are sent: as the WebAPI checks.
 * They go together, a way of spreading them and how many there are.
 */
export function habitRepeatsProblem(
  period: RecurringTaskPeriod,
): (value: HabitRepeatsValue) => string | null {
  return (value) => {
    if (value.strategy === null && value.count === null) {
      return null;
    }
    if (period === RecurringTaskPeriod.DAILY) {
      return "A daily habit does not repeat in its day";
    }
    if (value.strategy === null) {
      return "Pick how the repeats are spread";
    }
    if (value.count === null || !(value.count > 1)) {
      return "A habit that repeats does so 2 or more times";
    }
    return null;
  };
}

const emptyToNull = (value: string | undefined) =>
  value === undefined || value === "" ? null : value;

const emptyToNumber = (value: string | undefined) =>
  value === undefined || value === "" ? null : parseInt(value, 10);

export const HabitRowFormSchema = z.discriminatedUnion("row", [
  z.object({ row: z.literal("name"), name: z.string() }),
  z.object({ row: z.literal("key"), isKey: z.enum(["true", "false"]) }),
  z.object({
    row: z.literal("suspended"),
    suspended: z.enum(["true", "false"]),
  }),
  z.object({
    row: z.literal("life-plan"),
    aspect: z.string(),
    chapter: z.string().optional(),
    goal: z.string().optional(),
  }),
  z.object({ row: z.literal("stack"), stack: z.string().optional() }),
  z.object({ row: z.literal("eisen"), eisen: z.nativeEnum(Eisen) }),
  z.object({
    row: z.literal("difficulty"),
    difficulty: z.nativeEnum(Difficulty),
  }),
  z.object({
    row: z.literal("window"),
    actionableFromDay: z.string().optional(),
    actionableFromMonth: z.string().optional(),
    dueAtDay: z.string().optional(),
    dueAtMonth: z.string().optional(),
  }),
  z.object({ row: z.literal("skip-rule"), skipRule: z.string().optional() }),
  z.object({
    row: z.literal("repeats"),
    repeatsStrategy: z.nativeEnum(HabitRepeatsStrategy).or(z.literal("")),
    repeatsInPeriodCount: z.string().optional(),
  }),
  z.object({
    row: z.literal("calendar"),
    schedulability: z.nativeEnum(Schedulability),
    schedulingEventDurationMins: z.string().optional(),
    schedulingEventCount: z.string().optional(),
  }),
]);

export type HabitRowForm = z.infer<typeof HabitRowFormSchema>;

const NO_CHANGE = { should_change: false } as const;

/**
 * The update a row makes: what it posts changes, nothing else does.
 *
 * Life plan: the aspect, chapter and goal go together, so a chapter or goal
 * of another aspect is never left behind (the WebAPI refuses one). The window
 * and the repeats each go together too, as the WebAPI checks them together.
 */
export function habitRowUpdateArgs(
  refId: string,
  form: HabitRowForm,
): HabitUpdateArgs {
  const args: HabitUpdateArgs = {
    ref_id: refId,
    name: NO_CHANGE,
    aspect_ref_id: NO_CHANGE,
    chapter_ref_id: NO_CHANGE,
    goal_ref_id: NO_CHANGE,
    stack_ref_id: NO_CHANGE,
    is_key: NO_CHANGE,
    eisen: NO_CHANGE,
    difficulty: NO_CHANGE,
    actionable_from_day: NO_CHANGE,
    actionable_from_month: NO_CHANGE,
    due_at_day: NO_CHANGE,
    due_at_month: NO_CHANGE,
    skip_rule: NO_CHANGE,
    repeats_strategy: NO_CHANGE,
    repeats_in_period_count: NO_CHANGE,
    suspended: NO_CHANGE,
    ...noSchedulingParamsUpdateArgs(),
  };

  switch (form.row) {
    case "name":
      return { ...args, name: { should_change: true, value: form.name } };
    case "key":
      return {
        ...args,
        is_key: { should_change: true, value: form.isKey === "true" },
      };
    case "suspended":
      return {
        ...args,
        suspended: { should_change: true, value: form.suspended === "true" },
      };
    case "life-plan":
      return {
        ...args,
        aspect_ref_id: { should_change: true, value: form.aspect },
        chapter_ref_id: {
          should_change: true,
          value: emptyToNull(form.chapter),
        },
        goal_ref_id: { should_change: true, value: emptyToNull(form.goal) },
      };
    case "stack":
      return {
        ...args,
        stack_ref_id: { should_change: true, value: emptyToNull(form.stack) },
      };
    case "eisen":
      return { ...args, eisen: { should_change: true, value: form.eisen } };
    case "difficulty":
      return {
        ...args,
        difficulty: { should_change: true, value: form.difficulty },
      };
    case "window":
      return {
        ...args,
        actionable_from_day: {
          should_change: true,
          value: emptyToNumber(form.actionableFromDay),
        },
        actionable_from_month: {
          should_change: true,
          value: emptyToNumber(form.actionableFromMonth),
        },
        due_at_day: {
          should_change: true,
          value: emptyToNumber(form.dueAtDay),
        },
        due_at_month: {
          should_change: true,
          value: emptyToNumber(form.dueAtMonth),
        },
      };
    case "skip-rule":
      return {
        ...args,
        skip_rule: { should_change: true, value: emptyToNull(form.skipRule) },
      };
    case "repeats":
      return {
        ...args,
        repeats_strategy: {
          should_change: true,
          value: form.repeatsStrategy === "" ? null : form.repeatsStrategy,
        },
        repeats_in_period_count: {
          should_change: true,
          value: emptyToNumber(form.repeatsInPeriodCount),
        },
      };
    case "calendar":
      return { ...args, ...schedulingParamsUpdateArgs(form) };
  }
}
