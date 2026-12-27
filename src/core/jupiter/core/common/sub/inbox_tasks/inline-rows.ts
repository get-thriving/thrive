/**
 * The rows of an inbox task's inline editor (ADR 0029): what each one shows,
 * the fields it posts, and the update it makes of only those fields.
 *
 * A task its generator owns (a habit's, a chore's, a metric's...) takes its
 * name, key, priority, difficulty and dates from the generator, so only its
 * status is a row there; `isInboxTaskCoreFieldEditable` says which.
 */
import type {
  ADate,
  InboxTask,
  InboxTaskUpdateArgs,
} from "@jupiter/webapi-client";
import { Difficulty, Eisen, InboxTaskStatus } from "@jupiter/webapi-client";
import { z } from "zod";

export const INBOX_TASK_ROWS = [
  "name",
  "key",
  "status",
  "eisen",
  "difficulty",
  "dates",
] as const;

export type InboxTaskRow = (typeof INBOX_TASK_ROWS)[number];

export interface InboxTaskDatesValue {
  actionableDate: ADate | null;
  dueDate: ADate | null;
}

/** What each row shows of an inbox task. */
export function inboxTaskRowValues(inboxTask: InboxTask) {
  return {
    name: inboxTask.name as string,
    key: inboxTask.is_key,
    status: inboxTask.status,
    eisen: inboxTask.eisen,
    difficulty: inboxTask.difficulty,
    dates: {
      actionableDate: inboxTask.actionable_date ?? null,
      dueDate: inboxTask.due_date ?? null,
    } satisfies InboxTaskDatesValue,
  };
}

/** The fields each row posts. */
export const inboxTaskRowFields = {
  name: (name: string) => ({ name }),
  key: (isKey: boolean) => ({ isKey: isKey ? "true" : "false" }),
  status: (status: InboxTaskStatus) => ({ status }),
  eisen: (eisen: Eisen) => ({ eisen }),
  difficulty: (difficulty: Difficulty) => ({ difficulty }),
  dates: (value: InboxTaskDatesValue) => ({
    actionableDate: value.actionableDate ?? "",
    dueDate: value.dueDate ?? "",
  }),
};

/** Why a name would be refused, before it is sent. */
export function inboxTaskNameProblem(name: string): string | null {
  return name.trim() === "" ? "A task needs a name" : null;
}

/** Why dates would be refused, before they are sent: as the WebAPI checks. */
export function inboxTaskDatesProblem(
  value: InboxTaskDatesValue,
): string | null {
  if (
    value.actionableDate !== null &&
    value.dueDate !== null &&
    value.actionableDate > value.dueDate
  ) {
    return "The actionable date is after the due date";
  }
  return null;
}

const emptyToUndefined = (value: string | undefined) =>
  value === undefined || value === "" ? undefined : value;

export const InboxTaskRowFormSchema = z.discriminatedUnion("row", [
  z.object({ row: z.literal("name"), name: z.string() }),
  z.object({ row: z.literal("key"), isKey: z.enum(["true", "false"]) }),
  z.object({ row: z.literal("status"), status: z.nativeEnum(InboxTaskStatus) }),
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
]);

export type InboxTaskRowForm = z.infer<typeof InboxTaskRowFormSchema>;

const NO_CHANGE = { should_change: false } as const;

/** An update of an inbox task that changes nothing. */
export function inboxTaskNoUpdateArgs(refId: string): InboxTaskUpdateArgs {
  return {
    ref_id: refId,
    name: NO_CHANGE,
    status: NO_CHANGE,
    is_key: NO_CHANGE,
    eisen: NO_CHANGE,
    difficulty: NO_CHANGE,
    actionable_date: NO_CHANGE,
    due_date: NO_CHANGE,
  };
}

/** The update a row makes: what it posts changes, nothing else does. */
export function inboxTaskRowUpdateArgs(
  refId: string,
  form: InboxTaskRowForm,
): InboxTaskUpdateArgs {
  const args = inboxTaskNoUpdateArgs(refId);
  switch (form.row) {
    case "name":
      return { ...args, name: { should_change: true, value: form.name } };
    case "key":
      return {
        ...args,
        is_key: { should_change: true, value: form.isKey === "true" },
      };
    case "status":
      return { ...args, status: { should_change: true, value: form.status } };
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
          value: emptyToUndefined(form.actionableDate),
        },
        due_date: {
          should_change: true,
          value: emptyToUndefined(form.dueDate),
        },
      };
  }
}
