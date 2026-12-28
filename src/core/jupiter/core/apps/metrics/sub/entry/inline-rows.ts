/**
 * The rows of a metric entry's inline editor (ADR 0029): what each one shows,
 * the fields it posts, and the update it makes of only those fields. An entry
 * makes no tasks, so nothing waits for a sync.
 */
import type {
  MetricEntry,
  MetricEntryUpdateArgs,
} from "@jupiter/webapi-client";
import { z } from "zod";

import { aDateToDate } from "#/core/common/adate";

export const METRIC_ENTRY_ROWS = ["collection-time", "value"] as const;

/** What each row shows of an entry: the day as `yyyy-mm-dd`, the value as typed. */
export function metricEntryRowValues(entry: MetricEntry) {
  return {
    collectionTime: aDateToDate(entry.collection_time).toFormat("yyyy-MM-dd"),
    value: String(entry.value),
  };
}

/** The fields each row posts. */
export const metricEntryRowFields = {
  collectionTime: (collectionTime: string) => ({ collectionTime }),
  value: (value: string) => ({ value }),
};

/** Why a day would be refused, before it is sent. */
export function metricEntryCollectionTimeProblem(day: string): string | null {
  return day === "" ? "An entry needs the day it was collected" : null;
}

/** Why a value would be refused, before it is sent. */
export function metricEntryValueProblem(value: string): string | null {
  return value.trim() === "" || Number.isNaN(Number(value))
    ? "An entry needs a number"
    : null;
}

export const MetricEntryRowFormSchema = z.discriminatedUnion("row", [
  z.object({ row: z.literal("collection-time"), collectionTime: z.string() }),
  z.object({ row: z.literal("value"), value: z.string() }),
]);

export type MetricEntryRowForm = z.infer<typeof MetricEntryRowFormSchema>;

/** The update a row makes: what it posts changes, nothing else does. */
export function metricEntryRowUpdateArgs(
  refId: string,
  form: MetricEntryRowForm,
): MetricEntryUpdateArgs {
  switch (form.row) {
    case "collection-time":
      return {
        ref_id: refId,
        collection_time: { should_change: true, value: form.collectionTime },
        value: { should_change: false },
      };
    case "value":
      return {
        ref_id: refId,
        collection_time: { should_change: false },
        value: { should_change: true, value: parseFloat(form.value) },
      };
  }
}
