/**
 * The rows of a stack's inline editor (ADR 0029), for habit and chore
 * stacks alike: what each one shows, the fields it posts, and which of the
 * stack's fields it changes.
 *
 * A stack makes no tasks, so a row saves and nothing waits for a sync. What
 * is in a stack is a list of habits or chores; each page names its field.
 */
import { z } from "zod";

export const STACK_ROWS = ["name", "members", "life-plan"] as const;

export type StackRow = (typeof STACK_ROWS)[number];

export interface StackLifePlanValue {
  aspect: string;
  chapter: string | null;
  goal: string | null;
}

/** What a stack's rows read from it: a habit or a chore stack. */
export interface StackForRows {
  name: string;
  aspect_ref_id: string;
  chapter_ref_id?: string | null;
  goal_ref_id?: string | null;
}

/** What each row shows of a stack, and of what is in it. */
export function stackRowValues(stack: StackForRows, memberRefIds: string[]) {
  return {
    name: stack.name,
    members: memberRefIds,
    lifePlan: {
      aspect: stack.aspect_ref_id,
      chapter: stack.chapter_ref_id ?? null,
      goal: stack.goal_ref_id ?? null,
    } satisfies StackLifePlanValue,
  };
}

/** The fields each row posts. */
export const stackRowFields = {
  name: (name: string) => ({ name }),
  members: (refIds: string[]) => ({ members: refIds.join(",") }),
  lifePlan: (value: StackLifePlanValue) => ({
    aspect: value.aspect,
    chapter: value.chapter ?? "",
    goal: value.goal ?? "",
  }),
};

/** Why a name would be refused, before it is sent. */
export function stackNameProblem(name: string): string | null {
  return name.trim() === "" ? "A stack needs a name" : null;
}

export const StackRowFormSchema = z.discriminatedUnion("row", [
  z.object({ row: z.literal("name"), name: z.string() }),
  z.object({ row: z.literal("members"), members: z.string().optional() }),
  z.object({
    row: z.literal("life-plan"),
    aspect: z.string(),
    chapter: z.string().optional(),
    goal: z.string().optional(),
  }),
]);

export type StackRowForm = z.infer<typeof StackRowFormSchema>;

interface Change<T> {
  should_change: boolean;
  value?: T;
}

/** The fields of a stack's update that a row changes; the rest stay. */
export interface StackRowChanges {
  name: Change<string>;
  members: Change<string[]>;
  aspect_ref_id: Change<string>;
  chapter_ref_id: Change<string | null>;
  goal_ref_id: Change<string | null>;
}

const NO_CHANGE = { should_change: false } as const;

const emptyToNull = (value: string | undefined) =>
  value === undefined || value === "" ? null : value;

/**
 * What a row changes: what it posts, nothing else. The aspect, chapter and
 * goal go together, so a chapter or goal of another aspect is never left.
 */
export function stackRowChanges(form: StackRowForm): StackRowChanges {
  const changes: StackRowChanges = {
    name: NO_CHANGE,
    members: NO_CHANGE,
    aspect_ref_id: NO_CHANGE,
    chapter_ref_id: NO_CHANGE,
    goal_ref_id: NO_CHANGE,
  };
  switch (form.row) {
    case "name":
      return { ...changes, name: { should_change: true, value: form.name } };
    case "members":
      return {
        ...changes,
        members: {
          should_change: true,
          value: (form.members ?? "")
            .split(",")
            .map((refId) => refId.trim())
            .filter((refId) => refId.length > 0),
        },
      };
    case "life-plan":
      return {
        ...changes,
        aspect_ref_id: { should_change: true, value: form.aspect },
        chapter_ref_id: {
          should_change: true,
          value: emptyToNull(form.chapter),
        },
        goal_ref_id: { should_change: true, value: emptyToNull(form.goal) },
      };
  }
}
