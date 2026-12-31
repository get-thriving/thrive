/**
 * The rows of a chore's inline editor (ADR 0029): what each one shows, the
 * fields it posts, and the update it makes of only those fields.
 *
 * Every row is one call of `chore-update`, which changes the chore alone: its
 * inbox tasks catch up at the next sync. The rows whose fields the tasks copy
 * are `SYNCED_CHORE_ROWS`; a change to one leaves the chore waiting to sync.
 */
import type {
  Chore,
  ChoreUpdateArgs,
  RecurringTaskDueAtDay,
  RecurringTaskDueAtMonth,
} from "@jupiter/webapi-client";
import { Difficulty, Eisen, Schedulability } from "@jupiter/webapi-client";
import { z } from "zod";

import {
  noSchedulingParamsUpdateArgs,
  schedulingParamsUpdateArgs,
} from "#/core/common/scheduling-params-form";

export const CHORE_ROWS = [
  "name",
  "key",
  "suspended",
  "must-do",
  "life-plan",
  "stack",
  "eisen",
  "difficulty",
  "window",
  "skip-rule",
  "calendar",
  "dates",
] as const;

export type ChoreRow = (typeof CHORE_ROWS)[number];

/** The rows whose fields the chore's inbox tasks are made from. */
export const SYNCED_CHORE_ROWS: ReadonlySet<ChoreRow> = new Set<ChoreRow>([
  "name",
  "key",
  "eisen",
  "difficulty",
  "window",
  "skip-rule",
]);

export interface ChoreLifePlanValue {
  aspect: string;
  chapter: string | null;
  goal: string | null;
}

/** When in its period a chore's task is actionable from and due at. */
export interface ChoreWindowValue {
  actionableFromDay: RecurringTaskDueAtDay | null;
  actionableFromMonth: RecurringTaskDueAtMonth | null;
  dueAtDay: RecurringTaskDueAtDay | null;
  dueAtMonth: RecurringTaskDueAtMonth | null;
}

export interface ChoreCalendarValue {
  schedulability: Schedulability;
  eventDurationMins: number | null;
  eventCount: number | null;
}

/** The days a chore makes tasks in, as `yyyy-mm-dd`; no end is "". */
export interface ChoreDatesValue {
  start: string;
  end: string;
}

/** What each row shows of a chore. */
export function choreRowValues(chore: Chore) {
  return {
    name: chore.name as string,
    key: chore.is_key,
    suspended: chore.suspended,
    mustDo: chore.must_do,
    lifePlan: {
      aspect: chore.aspect_ref_id,
      chapter: chore.chapter_ref_id ?? null,
      goal: chore.goal_ref_id ?? null,
    } satisfies ChoreLifePlanValue,
    stack: chore.stack_ref_id ?? null,
    eisen: chore.gen_params.eisen,
    difficulty: chore.gen_params.difficulty,
    window: {
      actionableFromDay: chore.gen_params.actionable_from_day ?? null,
      actionableFromMonth: chore.gen_params.actionable_from_month ?? null,
      dueAtDay: chore.gen_params.due_at_day ?? null,
      dueAtMonth: chore.gen_params.due_at_month ?? null,
    } satisfies ChoreWindowValue,
    skipRule: (chore.gen_params.skip_rule as string | null | undefined) ?? "",
    calendar: {
      schedulability: chore.scheduling_params.schedulability,
      eventDurationMins: chore.scheduling_params.event_duration_mins ?? null,
      eventCount: chore.scheduling_params.event_count ?? null,
    } satisfies ChoreCalendarValue,
    dates: {
      start: chore.start_at_date as string,
      end: (chore.end_at_date as string | null | undefined) ?? "",
    } satisfies ChoreDatesValue,
  };
}

const numberField = (value: number | null) =>
  value === null ? "" : String(value);

const onOff = (value: boolean) => (value ? "true" : "false");

/** The fields each row posts. */
export const choreRowFields = {
  name: (name: string) => ({ name }),
  key: (isKey: boolean) => ({ isKey: onOff(isKey) }),
  suspended: (suspended: boolean) => ({ suspended: onOff(suspended) }),
  mustDo: (mustDo: boolean) => ({ mustDo: onOff(mustDo) }),
  lifePlan: (value: ChoreLifePlanValue) => ({
    aspect: value.aspect,
    chapter: value.chapter ?? "",
    goal: value.goal ?? "",
  }),
  stack: (stack: string | null) => ({ stack: stack ?? "" }),
  eisen: (eisen: Eisen) => ({ eisen }),
  difficulty: (difficulty: Difficulty) => ({ difficulty }),
  window: (value: ChoreWindowValue) => ({
    actionableFromDay: numberField(value.actionableFromDay),
    actionableFromMonth: numberField(value.actionableFromMonth),
    dueAtDay: numberField(value.dueAtDay),
    dueAtMonth: numberField(value.dueAtMonth),
  }),
  skipRule: (skipRule: string) => ({ skipRule }),
  calendar: (value: ChoreCalendarValue) => ({
    schedulability: value.schedulability,
    schedulingEventDurationMins: numberField(value.eventDurationMins),
    schedulingEventCount: numberField(value.eventCount),
  }),
  dates: (value: ChoreDatesValue) => ({
    startAtDate: value.start,
    endAtDate: value.end,
  }),
};

/** Why a name would be refused, before it is sent. */
export function choreNameProblem(name: string): string | null {
  return name.trim() === "" ? "A chore needs a name" : null;
}

/** Why the dates would be refused, before they are sent: as the WebAPI checks. */
export function choreDatesProblem(value: ChoreDatesValue): string | null {
  if (value.start === "") {
    return "A chore needs a start date";
  }
  // As `yyyy-mm-dd`, the days sort as their text does.
  if (value.end !== "" && value.end <= value.start) {
    return "The end must come after the start";
  }
  return null;
}

const emptyToNull = (value: string | undefined) =>
  value === undefined || value === "" ? null : value;

const emptyToNumber = (value: string | undefined) =>
  value === undefined || value === "" ? null : parseInt(value, 10);

export const ChoreRowFormSchema = z.discriminatedUnion("row", [
  z.object({ row: z.literal("name"), name: z.string() }),
  z.object({ row: z.literal("key"), isKey: z.enum(["true", "false"]) }),
  z.object({
    row: z.literal("suspended"),
    suspended: z.enum(["true", "false"]),
  }),
  z.object({ row: z.literal("must-do"), mustDo: z.enum(["true", "false"]) }),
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
    row: z.literal("calendar"),
    schedulability: z.nativeEnum(Schedulability),
    schedulingEventDurationMins: z.string().optional(),
    schedulingEventCount: z.string().optional(),
  }),
  z.object({
    row: z.literal("dates"),
    startAtDate: z.string(),
    endAtDate: z.string().optional(),
  }),
]);

export type ChoreRowForm = z.infer<typeof ChoreRowFormSchema>;

const NO_CHANGE = { should_change: false } as const;

/**
 * The update a row makes: what it posts changes, nothing else does.
 *
 * Life plan: the aspect, chapter and goal go together, so a chapter or goal
 * of another aspect is never left behind (the WebAPI refuses one). The window
 * and the dates each go together too, as the WebAPI checks them together.
 */
export function choreRowUpdateArgs(
  refId: string,
  form: ChoreRowForm,
): ChoreUpdateArgs {
  const args: ChoreUpdateArgs = {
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
    must_do: NO_CHANGE,
    skip_rule: NO_CHANGE,
    start_at_date: NO_CHANGE,
    end_at_date: NO_CHANGE,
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
    case "must-do":
      return {
        ...args,
        must_do: { should_change: true, value: form.mustDo === "true" },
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
    case "calendar":
      return { ...args, ...schedulingParamsUpdateArgs(form) };
    case "dates":
      return {
        ...args,
        start_at_date: { should_change: true, value: form.startAtDate },
        end_at_date: {
          should_change: true,
          value: emptyToNull(form.endAtDate),
        },
      };
  }
}
