/**
 * The rows of an occasion's inline editor (ADR 0029): what each one shows,
 * the fields it posts, and the update it makes of only those fields.
 *
 * Every row is one call of `occasion-update`, which changes the occasion
 * alone: its tasks and calendar blocks catch up at the next sync. The rows
 * whose fields they copy are `SYNCED_OCCASION_ROWS`; a change to one leaves
 * the occasion waiting to sync.
 */
import type { Occasion, OccasionUpdateArgs } from "@jupiter/webapi-client";
import { OccasionKind, Schedulability } from "@jupiter/webapi-client";
import { z } from "zod";

import {
  noSchedulingParamsUpdateArgs,
  schedulingParamsUpdateArgs,
} from "#/core/common/scheduling-params-form";

export const OCCASION_ROWS = ["name", "kind", "date", "calendar"] as const;

export type OccasionRow = (typeof OCCASION_ROWS)[number];

/** The rows whose fields the occasion's tasks and blocks are made from. */
export const SYNCED_OCCASION_ROWS: ReadonlySet<OccasionRow> =
  new Set<OccasionRow>(["name", "kind", "date"]);

export interface OccasionCalendarValue {
  schedulability: Schedulability;
  eventDurationMins: number | null;
  eventCount: number | null;
}

/** What each row shows of an occasion. */
export function occasionRowValues(occasion: Occasion) {
  return {
    name: occasion.name as string,
    kind: occasion.kind,
    date: occasion.date as string,
    calendar: {
      schedulability: occasion.scheduling_params.schedulability,
      eventDurationMins: occasion.scheduling_params.event_duration_mins ?? null,
      eventCount: occasion.scheduling_params.event_count ?? null,
    } satisfies OccasionCalendarValue,
  };
}

const numberField = (value: number | null) =>
  value === null ? "" : String(value);

/** The fields each row posts. */
export const occasionRowFields = {
  name: (name: string) => ({ name }),
  kind: (kind: OccasionKind) => ({ kind }),
  date: (date: string) => ({ date }),
  calendar: (value: OccasionCalendarValue) => ({
    schedulability: value.schedulability,
    schedulingEventDurationMins: numberField(value.eventDurationMins),
    schedulingEventCount: numberField(value.eventCount),
  }),
};

/** Why a name would be refused, before it is sent. */
export function occasionNameProblem(name: string): string | null {
  return name.trim() === "" ? "An occasion needs a name" : null;
}

/** Why a date would be refused, before it is sent. */
export function occasionDateProblem(date: string): string | null {
  return date === "" ? "An occasion needs a day" : null;
}

export const OccasionRowFormSchema = z.discriminatedUnion("row", [
  z.object({ row: z.literal("name"), name: z.string() }),
  z.object({ row: z.literal("kind"), kind: z.nativeEnum(OccasionKind) }),
  z.object({ row: z.literal("date"), date: z.string() }),
  z.object({
    row: z.literal("calendar"),
    schedulability: z.nativeEnum(Schedulability),
    schedulingEventDurationMins: z.string().optional(),
    schedulingEventCount: z.string().optional(),
  }),
]);

export type OccasionRowForm = z.infer<typeof OccasionRowFormSchema>;

const NO_CHANGE = { should_change: false } as const;

/** The update that changes nothing of an occasion. */
export function occasionNoUpdateArgs(refId: string): OccasionUpdateArgs {
  return {
    ref_id: refId,
    name: NO_CHANGE,
    kind: NO_CHANGE,
    date: NO_CHANGE,
    ...noSchedulingParamsUpdateArgs(),
  };
}

/** The update a row makes: what it posts changes, nothing else does. */
export function occasionRowUpdateArgs(
  refId: string,
  form: OccasionRowForm,
): OccasionUpdateArgs {
  const args = occasionNoUpdateArgs(refId);
  switch (form.row) {
    case "name":
      return { ...args, name: { should_change: true, value: form.name } };
    case "kind":
      return { ...args, kind: { should_change: true, value: form.kind } };
    case "date":
      return { ...args, date: { should_change: true, value: form.date } };
    case "calendar":
      return { ...args, ...schedulingParamsUpdateArgs(form) };
  }
}
