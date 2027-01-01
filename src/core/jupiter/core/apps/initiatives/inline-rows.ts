/**
 * The rows of an initiative's inline editor (ADR 0029): what each one shows, the
 * fields it posts, and the update it makes of only those fields.
 */
import type {
  Initiative,
  InitiativeDate,
  InitiativeUpdateArgs,
} from "@jupiter/webapi-client";
import { InitiativeStatus } from "@jupiter/webapi-client";
import { z } from "zod";

import {
  initiativeDateFirstDay,
  initiativeDateLastDay,
} from "#/core/apps/initiatives/initiative-date";

export type InitiativeRow = "name" | "key" | "status" | "dates" | "life-plan";

/**
 * The rows that change only what they show. The progress of the outcomes and efforts
 * depends on the others, so the page loads again after one of those.
 */
export const INITIATIVE_ROWS_ON_THEIR_OWN: readonly string[] = [
  "name",
  "key",
  "life-plan",
] satisfies InitiativeRow[];

export interface InitiativeLifePlanValue {
  aspect: string;
  chapter: string | null;
  goal: string | null;
}

export interface InitiativeDatesValue {
  start: InitiativeDate;
  end: InitiativeDate;
}

/** What each row shows of an initiative. */
export function initiativeRowValues(initiative: Initiative) {
  return {
    name: initiative.name as string,
    key: initiative.is_key,
    status: initiative.status,
    dates: {
      start: initiative.start_date,
      end: initiative.end_date,
    } satisfies InitiativeDatesValue,
    lifePlan: {
      aspect: initiative.aspect_ref_id,
      chapter: initiative.chapter_ref_id ?? null,
      goal: initiative.goal_ref_id ?? null,
    } satisfies InitiativeLifePlanValue,
  };
}

/** The fields each row posts. */
export const initiativeRowFields = {
  name: (name: string) => ({ name }),
  key: (isKey: boolean) => ({ isKey: isKey ? "true" : "false" }),
  status: (status: InitiativeStatus) => ({ status }),
  dates: (value: InitiativeDatesValue) => ({
    startDate: value.start,
    endDate: value.end,
  }),
  lifePlan: (value: InitiativeLifePlanValue) => ({
    aspect: value.aspect,
    chapter: value.chapter ?? "",
    goal: value.goal ?? "",
  }),
};

/** Why a name would be refused, before it is sent. */
export function initiativeNameProblem(name: string): string | null {
  return name.trim() === "" ? "An initiative needs a name" : null;
}

/** Why dates would be refused, before they are sent. */
export function initiativeDatesProblem(
  value: InitiativeDatesValue,
): string | null {
  return initiativeDateLastDay(value.end) < initiativeDateFirstDay(value.start)
    ? "It would end before it starts"
    : null;
}

export const InitiativeRowFormSchema = z.discriminatedUnion("row", [
  z.object({ row: z.literal("name"), name: z.string() }),
  z.object({ row: z.literal("key"), isKey: z.enum(["true", "false"]) }),
  z.object({
    row: z.literal("status"),
    status: z.nativeEnum(InitiativeStatus),
  }),
  z.object({
    row: z.literal("dates"),
    startDate: z.string(),
    endDate: z.string(),
  }),
  z.object({
    row: z.literal("life-plan"),
    aspect: z.string(),
    chapter: z.string().optional(),
    goal: z.string().optional(),
  }),
]);

export type InitiativeRowForm = z.infer<typeof InitiativeRowFormSchema>;

const NO_CHANGE = { should_change: false } as const;

function change<V>(value: V) {
  return { should_change: true, value } as const;
}

/** The update a row makes: what it posts changes, nothing else does. */
export function initiativeRowUpdateArgs(
  refId: string,
  form: InitiativeRowForm,
): InitiativeUpdateArgs {
  const args: InitiativeUpdateArgs = {
    ref_id: refId,
    name: NO_CHANGE,
    status: NO_CHANGE,
    aspect_ref_id: NO_CHANGE,
    chapter_ref_id: NO_CHANGE,
    goal_ref_id: NO_CHANGE,
    is_key: NO_CHANGE,
    start_date: NO_CHANGE,
    end_date: NO_CHANGE,
  };
  switch (form.row) {
    case "name":
      return { ...args, name: change(form.name) };
    case "key":
      return { ...args, is_key: change(form.isKey === "true") };
    case "status":
      return { ...args, status: change(form.status) };
    case "dates":
      return {
        ...args,
        start_date: change(form.startDate),
        end_date: change(form.endDate),
      };
    case "life-plan":
      // They go together, so a chapter or goal of another aspect is never left
      // behind (the WebAPI refuses one).
      return {
        ...args,
        aspect_ref_id: change(form.aspect),
        chapter_ref_id: change(form.chapter || undefined),
        goal_ref_id: change(form.goal || undefined),
      };
  }
}
