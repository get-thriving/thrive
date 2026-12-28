/**
 * The rows of a todo's inline editor (ADR 0029): what each one shows, the
 * fields it posts, and the update it makes of only those fields.
 *
 * A todo's status, key flag, eisen, difficulty and dates live on its inbox
 * task, and `todo-task-update` writes both, so every row is one call of it.
 */
import type {
  ADate,
  InboxTask,
  TodoTask,
  TodoTaskUpdateArgs,
} from "@jupiter/webapi-client";
import {
  Difficulty,
  Eisen,
  InboxTaskStatus,
  Schedulability,
} from "@jupiter/webapi-client";
import { z } from "zod";

import {
  noSchedulingParamsUpdateArgs,
  schedulingParamsUpdateArgs,
} from "#/core/common/scheduling-params-form";

export const TODO_TASK_ROWS = [
  "name",
  "status",
  "key",
  "life-plan",
  "eisen",
  "difficulty",
  "dates",
  "calendar",
] as const;

export type TodoTaskRow = (typeof TODO_TASK_ROWS)[number];

export interface TodoTaskLifePlanValue {
  aspect: string;
  chapter: string | null;
  goal: string | null;
}

export interface TodoTaskDatesValue {
  actionableDate: ADate | null;
  dueDate: ADate | null;
}

export interface TodoTaskCalendarValue {
  schedulability: Schedulability;
  eventDurationMins: number | null;
  eventCount: number | null;
}

/** What each row shows of a todo and its inbox task. */
export function todoTaskRowValues(todoTask: TodoTask, inboxTask: InboxTask) {
  return {
    name: inboxTask.name as string,
    status: inboxTask.status,
    key: inboxTask.is_key,
    lifePlan: {
      aspect: todoTask.aspect_ref_id,
      chapter: todoTask.chapter_ref_id ?? null,
      goal: todoTask.goal_ref_id ?? null,
    } satisfies TodoTaskLifePlanValue,
    eisen: inboxTask.eisen,
    difficulty: inboxTask.difficulty,
    dates: {
      actionableDate: inboxTask.actionable_date ?? null,
      dueDate: inboxTask.due_date ?? null,
    } satisfies TodoTaskDatesValue,
    calendar: {
      schedulability: todoTask.scheduling_params.schedulability,
      eventDurationMins: todoTask.scheduling_params.event_duration_mins ?? null,
      eventCount: todoTask.scheduling_params.event_count ?? null,
    } satisfies TodoTaskCalendarValue,
  };
}

/** The fields each row posts. */
export const todoTaskRowFields = {
  name: (name: string) => ({ name }),
  status: (status: InboxTaskStatus) => ({ status }),
  key: (isKey: boolean) => ({ isKey: isKey ? "true" : "false" }),
  lifePlan: (value: TodoTaskLifePlanValue) => ({
    aspect: value.aspect,
    chapter: value.chapter ?? "",
    goal: value.goal ?? "",
  }),
  eisen: (eisen: Eisen) => ({ eisen }),
  difficulty: (difficulty: Difficulty) => ({ difficulty }),
  dates: (value: TodoTaskDatesValue) => ({
    actionableDate: value.actionableDate ?? "",
    dueDate: value.dueDate ?? "",
  }),
  calendar: (value: TodoTaskCalendarValue) => ({
    schedulability: value.schedulability,
    schedulingEventDurationMins:
      value.eventDurationMins === null ? "" : String(value.eventDurationMins),
    schedulingEventCount:
      value.eventCount === null ? "" : String(value.eventCount),
  }),
};

/** Why a name would be refused, before it is sent. */
export function todoTaskNameProblem(name: string): string | null {
  return name.trim() === "" ? "A todo needs a name" : null;
}

/** Why dates would be refused, before they are sent: as the WebAPI checks. */
export function todoTaskDatesProblem(value: TodoTaskDatesValue): string | null {
  if (
    value.actionableDate !== null &&
    value.dueDate !== null &&
    value.actionableDate > value.dueDate
  ) {
    return "The actionable date is after the due date";
  }
  return null;
}

const emptyToNull = (value: string | undefined) =>
  value === undefined || value === "" ? null : value;

export const TodoTaskRowFormSchema = z.discriminatedUnion("row", [
  z.object({ row: z.literal("name"), name: z.string() }),
  z.object({ row: z.literal("status"), status: z.nativeEnum(InboxTaskStatus) }),
  z.object({ row: z.literal("key"), isKey: z.enum(["true", "false"]) }),
  z.object({
    row: z.literal("life-plan"),
    aspect: z.string(),
    chapter: z.string().optional(),
    goal: z.string().optional(),
  }),
  z.object({ row: z.literal("eisen"), eisen: z.nativeEnum(Eisen) }),
  z.object({
    row: z.literal("difficulty"),
    difficulty: z.nativeEnum(Difficulty),
  }),
  z.object({
    row: z.literal("dates"),
    actionableDate: z.string().optional(),
    dueDate: z.string().optional(),
  }),
  z.object({
    row: z.literal("calendar"),
    schedulability: z.nativeEnum(Schedulability),
    schedulingEventDurationMins: z.string().optional(),
    schedulingEventCount: z.string().optional(),
  }),
]);

export type TodoTaskRowForm = z.infer<typeof TodoTaskRowFormSchema>;

const NO_CHANGE = { should_change: false } as const;

/**
 * The update a row makes: what it posts changes, nothing else does.
 *
 * Life plan: the aspect, chapter and goal go together, so a chapter or goal
 * of another aspect is never left behind (the WebAPI refuses one).
 */
export function todoTaskRowUpdateArgs(
  refId: string,
  form: TodoTaskRowForm,
): TodoTaskUpdateArgs {
  const args: TodoTaskUpdateArgs = {
    ref_id: refId,
    name: NO_CHANGE,
    status: NO_CHANGE,
    aspect_ref_id: NO_CHANGE,
    chapter_ref_id: NO_CHANGE,
    goal_ref_id: NO_CHANGE,
    is_key: NO_CHANGE,
    eisen: NO_CHANGE,
    difficulty: NO_CHANGE,
    actionable_date: NO_CHANGE,
    due_date: NO_CHANGE,
    ...noSchedulingParamsUpdateArgs(),
  };

  switch (form.row) {
    case "name":
      return { ...args, name: { should_change: true, value: form.name } };
    case "status":
      return { ...args, status: { should_change: true, value: form.status } };
    case "key":
      return {
        ...args,
        is_key: { should_change: true, value: form.isKey === "true" },
      };
    case "life-plan":
      return {
        ...args,
        aspect_ref_id: { should_change: true, value: form.aspect },
        chapter_ref_id: {
          should_change: true,
          value: emptyToNull(form.chapter) ?? undefined,
        },
        goal_ref_id: {
          should_change: true,
          value: emptyToNull(form.goal) ?? undefined,
        },
      };
    case "eisen":
      return { ...args, eisen: { should_change: true, value: form.eisen } };
    case "difficulty":
      return {
        ...args,
        difficulty: { should_change: true, value: form.difficulty },
      };
    case "dates":
      return {
        ...args,
        actionable_date: {
          should_change: true,
          value: emptyToNull(form.actionableDate),
        },
        due_date: { should_change: true, value: emptyToNull(form.dueDate) },
      };
    case "calendar":
      return { ...args, ...schedulingParamsUpdateArgs(form) };
  }
}
