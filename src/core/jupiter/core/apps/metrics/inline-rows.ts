/**
 * The rows of a metric's inline editor (ADR 0029): what each one shows, the
 * fields it posts, and the update it makes of only those fields.
 *
 * Every row is one call of `metric-update`, which changes the metric alone:
 * its collection tasks catch up at the next sync. The rows whose fields the
 * tasks copy are `SYNCED_METRIC_ROWS`; a change to one leaves the metric
 * waiting to sync.
 */
import type {
  Metric,
  MetricUpdateArgs,
  RecurringTaskDueAtDay,
  RecurringTaskDueAtMonth,
} from "@jupiter/webapi-client";
import {
  Difficulty,
  Eisen,
  MetricDirection,
  RecurringTaskPeriod,
  Schedulability,
} from "@jupiter/webapi-client";
import { z } from "zod";

import {
  noSchedulingParamsUpdateArgs,
  schedulingParamsUpdateArgs,
} from "#/core/common/scheduling-params-form";

export const METRIC_ROWS = [
  "name",
  "key",
  "icon",
  "direction",
  "collection",
  "eisen",
  "difficulty",
  "window",
  "calendar",
] as const;

export type MetricRow = (typeof METRIC_ROWS)[number];

/** The rows whose fields the metric's collection tasks are made from. */
export const SYNCED_METRIC_ROWS: ReadonlySet<MetricRow> = new Set<MetricRow>([
  "name",
  "collection",
  "eisen",
  "difficulty",
  "window",
]);

/** How often a metric is collected, or "none" when it is not. */
export type MetricCollectionValue = RecurringTaskPeriod | "none";

/** When in its period a collection task is actionable from and due at. */
export interface MetricWindowValue {
  actionableFromDay: RecurringTaskDueAtDay | null;
  actionableFromMonth: RecurringTaskDueAtMonth | null;
  dueAtDay: RecurringTaskDueAtDay | null;
  dueAtMonth: RecurringTaskDueAtMonth | null;
}

export interface MetricCalendarValue {
  schedulability: Schedulability;
  eventDurationMins: number | null;
  eventCount: number | null;
}

/** What each row shows of a metric. */
export function metricRowValues(metric: Metric) {
  const params = metric.collection_params ?? null;
  return {
    name: metric.name as string,
    key: metric.is_key,
    icon: (metric.icon as string | null | undefined) ?? "",
    direction: metric.metric_direction,
    collection: (params?.period ?? "none") as MetricCollectionValue,
    eisen: params?.eisen ?? Eisen.REGULAR,
    difficulty: params?.difficulty ?? Difficulty.EASY,
    window: {
      actionableFromDay: params?.actionable_from_day ?? null,
      actionableFromMonth: params?.actionable_from_month ?? null,
      dueAtDay: params?.due_at_day ?? null,
      dueAtMonth: params?.due_at_month ?? null,
    } satisfies MetricWindowValue,
    calendar: {
      schedulability: metric.scheduling_params.schedulability,
      eventDurationMins: metric.scheduling_params.event_duration_mins ?? null,
      eventCount: metric.scheduling_params.event_count ?? null,
    } satisfies MetricCalendarValue,
  };
}

const numberField = (value: number | null) =>
  value === null ? "" : String(value);

/** The fields each row posts. */
export const metricRowFields = {
  name: (name: string) => ({ name }),
  key: (isKey: boolean) => ({ isKey: isKey ? "true" : "false" }),
  icon: (icon: string) => ({ icon }),
  direction: (direction: MetricDirection) => ({ metricDirection: direction }),
  collection: (period: MetricCollectionValue) => ({ collectionPeriod: period }),
  eisen: (eisen: Eisen) => ({ collectionEisen: eisen }),
  difficulty: (difficulty: Difficulty) => ({
    collectionDifficulty: difficulty,
  }),
  window: (value: MetricWindowValue) => ({
    collectionActionableFromDay: numberField(value.actionableFromDay),
    collectionActionableFromMonth: numberField(value.actionableFromMonth),
    collectionDueAtDay: numberField(value.dueAtDay),
    collectionDueAtMonth: numberField(value.dueAtMonth),
  }),
  calendar: (value: MetricCalendarValue) => ({
    schedulability: value.schedulability,
    schedulingEventDurationMins: numberField(value.eventDurationMins),
    schedulingEventCount: numberField(value.eventCount),
  }),
};

/** Why a name would be refused, before it is sent. */
export function metricNameProblem(name: string): string | null {
  return name.trim() === "" ? "A metric needs a name" : null;
}

const emptyToNumber = (value: string | undefined) =>
  value === undefined || value === "" ? null : parseInt(value, 10);

export const MetricRowFormSchema = z.discriminatedUnion("row", [
  z.object({ row: z.literal("name"), name: z.string() }),
  z.object({ row: z.literal("key"), isKey: z.enum(["true", "false"]) }),
  z.object({ row: z.literal("icon"), icon: z.string().optional() }),
  z.object({
    row: z.literal("direction"),
    metricDirection: z.nativeEnum(MetricDirection),
  }),
  z.object({
    row: z.literal("collection"),
    collectionPeriod: z.union([
      z.nativeEnum(RecurringTaskPeriod),
      z.literal("none"),
    ]),
  }),
  z.object({
    row: z.literal("eisen"),
    collectionEisen: z.nativeEnum(Eisen),
  }),
  z.object({
    row: z.literal("difficulty"),
    collectionDifficulty: z.nativeEnum(Difficulty),
  }),
  z.object({
    row: z.literal("window"),
    collectionActionableFromDay: z.string().optional(),
    collectionActionableFromMonth: z.string().optional(),
    collectionDueAtDay: z.string().optional(),
    collectionDueAtMonth: z.string().optional(),
  }),
  z.object({
    row: z.literal("calendar"),
    schedulability: z.nativeEnum(Schedulability),
    schedulingEventDurationMins: z.string().optional(),
    schedulingEventCount: z.string().optional(),
  }),
]);

export type MetricRowForm = z.infer<typeof MetricRowFormSchema>;

const NO_CHANGE = { should_change: false } as const;

const CLEARED = { should_change: true, value: null } as const;

/**
 * The update a row makes: what it posts changes, nothing else does.
 *
 * A new period clears the window, whose days belong to the old one; no
 * period stops the collection, and the rest of its params with it. The window
 * goes together, as the WebAPI checks it together.
 */
export function metricRowUpdateArgs(
  refId: string,
  form: MetricRowForm,
): MetricUpdateArgs {
  const args: MetricUpdateArgs = {
    ref_id: refId,
    name: NO_CHANGE,
    is_key: NO_CHANGE,
    icon: NO_CHANGE,
    metric_direction: NO_CHANGE,
    collection_period: NO_CHANGE,
    collection_eisen: NO_CHANGE,
    collection_difficulty: NO_CHANGE,
    collection_actionable_from_day: NO_CHANGE,
    collection_actionable_from_month: NO_CHANGE,
    collection_due_at_day: NO_CHANGE,
    collection_due_at_month: NO_CHANGE,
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
    case "icon":
      return {
        ...args,
        icon: {
          should_change: true,
          value: form.icon === undefined || form.icon === "" ? null : form.icon,
        },
      };
    case "direction":
      return {
        ...args,
        metric_direction: { should_change: true, value: form.metricDirection },
      };
    case "collection":
      return {
        ...args,
        collection_period: {
          should_change: true,
          value:
            form.collectionPeriod === "none" ? null : form.collectionPeriod,
        },
        collection_actionable_from_day: CLEARED,
        collection_actionable_from_month: CLEARED,
        collection_due_at_day: CLEARED,
        collection_due_at_month: CLEARED,
      };
    case "eisen":
      return {
        ...args,
        collection_eisen: { should_change: true, value: form.collectionEisen },
      };
    case "difficulty":
      return {
        ...args,
        collection_difficulty: {
          should_change: true,
          value: form.collectionDifficulty,
        },
      };
    case "window":
      return {
        ...args,
        collection_actionable_from_day: {
          should_change: true,
          value: emptyToNumber(form.collectionActionableFromDay),
        },
        collection_actionable_from_month: {
          should_change: true,
          value: emptyToNumber(form.collectionActionableFromMonth),
        },
        collection_due_at_day: {
          should_change: true,
          value: emptyToNumber(form.collectionDueAtDay),
        },
        collection_due_at_month: {
          should_change: true,
          value: emptyToNumber(form.collectionDueAtMonth),
        },
      };
    case "calendar":
      return { ...args, ...schedulingParamsUpdateArgs(form) };
  }
}
