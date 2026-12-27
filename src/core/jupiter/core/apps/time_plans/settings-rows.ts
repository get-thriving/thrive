import type {
  TimePlanLoadSettingsResult,
  TimePlanUpdateSettingsArgs,
} from "@jupiter/webapi-client";
import {
  Difficulty,
  Eisen,
  TimePlanGenerationApproach,
  RecurringTaskPeriod,
  Schedulability,
} from "@jupiter/webapi-client";
import { z } from "zod";

import {
  SchedulingParamsFormFields,
  noSchedulingParamsUpdateArgs,
  schedulingParamsUpdateArgs,
} from "#/core/common/scheduling-params-form";

/**
 * The rows of the time plan settings page (ADR 0029). They save through the
 * settings' update, which makes the time plans and their tasks there and then,
 * so there is nothing to sync. That update checks the fields against each
 * other, so a row that changes the periods or the approach also sends the
 * days in advance and the planning task's params that go with it.
 */

/** How many days ahead a period's plan is made, when it is new. */
export const DEFAULT_DAYS_IN_ADVANCE = 1;

const daysField = (period: RecurringTaskPeriod) =>
  `daysInAdvance${period.charAt(0).toUpperCase()}${period.slice(1)}`;

export const TimePlanSettingsRowFormSchema = z.discriminatedUnion("row", [
  z.object({ row: z.literal("periods"), periods: z.string().default("") }),
  z.object({
    row: z.literal("approach"),
    generationApproach: z.nativeEnum(TimePlanGenerationApproach),
  }),
  z.object({ row: z.literal("aspects"), include: z.enum(["true", "false"]) }),
  z.object({ row: z.literal("goals"), include: z.enum(["true", "false"]) }),
  z.object({ row: z.literal("eisen"), planningTaskEisen: z.nativeEnum(Eisen) }),
  z.object({
    row: z.literal("difficulty"),
    planningTaskDifficulty: z.nativeEnum(Difficulty),
  }),
  z.object({ row: z.literal("calendar"), ...SchedulingParamsFormFields }),
  z.object({
    row: z.literal("days-in-advance"),
    ...Object.fromEntries(
      Object.values(RecurringTaskPeriod).map((period) => [
        daysField(period),
        z.coerce.number().int().min(0).optional(),
      ]),
    ),
  }),
]);

export type TimePlanSettingsRowForm = z.infer<
  typeof TimePlanSettingsRowFormSchema
>;

export interface TimePlanSettingsValues {
  periods: RecurringTaskPeriod[];
  approach: TimePlanGenerationApproach;
  aspects: boolean;
  goals: boolean;
  eisen: Eisen;
  difficulty: Difficulty;
  calendar: {
    schedulability: Schedulability;
    eventDurationMins: number | null;
    eventCount: number | null;
  };
  /** A period's days, or null while its box is cleared. */
  daysInAdvance: Partial<Record<RecurringTaskPeriod, number | null>>;
}

/** What each row shows, from the settings as loaded. */
export function timePlanSettingsValues(
  settings: TimePlanLoadSettingsResult,
): TimePlanSettingsValues {
  const scheduling = settings.planning_task_scheduling_params;
  return {
    periods: settings.periods,
    approach: settings.generation_approach,
    aspects: settings.include_aspects_in_note,
    goals: settings.include_goals_in_note,
    eisen: settings.planning_task_gen_params?.eisen ?? Eisen.IMPORTANT,
    difficulty:
      settings.planning_task_gen_params?.difficulty ?? Difficulty.EASY,
    calendar: {
      schedulability:
        scheduling?.schedulability ?? Schedulability.NOT_SCHEDULABLE,
      eventDurationMins: scheduling?.event_duration_mins ?? null,
      eventCount: scheduling?.event_count ?? null,
    },
    daysInAdvance: settings.generation_in_advance_days,
  };
}

const numberField = (value: number | null | undefined) =>
  value === null || value === undefined ? "" : String(value);

/** Why the days in advance would be refused, before they are sent. */
export function daysInAdvanceProblem(
  value: TimePlanSettingsValues["daysInAdvance"],
): string | null {
  return Object.values(value).some((days) => days === null)
    ? "Each period needs its days in advance"
    : null;
}

/** How each row posts its value. */
export const timePlanSettingsRowFields = {
  periods: (value: RecurringTaskPeriod[]) => ({ periods: value.join(",") }),
  approach: (value: TimePlanGenerationApproach) => ({
    generationApproach: value,
  }),
  aspects: (value: boolean) => ({ include: String(value) }),
  goals: (value: boolean) => ({ include: String(value) }),
  eisen: (value: Eisen) => ({ planningTaskEisen: value }),
  difficulty: (value: Difficulty) => ({ planningTaskDifficulty: value }),
  calendar: (value: TimePlanSettingsValues["calendar"]) => ({
    schedulability: value.schedulability,
    schedulingEventDurationMins: numberField(value.eventDurationMins),
    schedulingEventCount: numberField(value.eventCount),
  }),
  daysInAdvance: (value: TimePlanSettingsValues["daysInAdvance"]) =>
    Object.fromEntries(
      Object.values(RecurringTaskPeriod).map((period) => [
        daysField(period),
        numberField(value[period]),
      ]),
    ),
};

const keep = { should_change: false } as const;
const change = <T>(value: T) => ({ should_change: true, value });

/** The update that changes nothing. */
export function timePlanSettingsNoUpdateArgs(): TimePlanUpdateSettingsArgs {
  return {
    periods: keep,
    generation_approach: keep,
    generation_in_advance_days: keep,
    planning_task_eisen: keep,
    planning_task_difficulty: keep,
    include_aspects_in_note: keep,
    include_goals_in_note: keep,
    ...noSchedulingParamsUpdateArgs(),
  };
}

/** The days in advance for these periods, keeping those already set. */
function daysFor(
  periods: RecurringTaskPeriod[],
  approach: TimePlanGenerationApproach,
  current: Partial<Record<RecurringTaskPeriod, number>>,
): Record<string, number> {
  if (approach === TimePlanGenerationApproach.NONE) {
    return {};
  }
  return Object.fromEntries(
    periods.map((period) => [
      period,
      current[period] ?? DEFAULT_DAYS_IN_ADVANCE,
    ]),
  );
}

/** The planning task's params for an approach, keeping those already set. */
function planningTaskFor(
  approach: TimePlanGenerationApproach,
  current: TimePlanLoadSettingsResult,
) {
  const both = approach === TimePlanGenerationApproach.BOTH_PLAN_AND_TASK;
  return {
    planning_task_eisen: change(
      both
        ? (current.planning_task_gen_params?.eisen ?? Eisen.IMPORTANT)
        : null,
    ),
    planning_task_difficulty: change(
      both
        ? (current.planning_task_gen_params?.difficulty ?? Difficulty.EASY)
        : null,
    ),
  };
}

/** The update a row makes, given the settings as they are now. */
export function timePlanSettingsRowUpdateArgs(
  current: TimePlanLoadSettingsResult,
  form: TimePlanSettingsRowForm,
): TimePlanUpdateSettingsArgs {
  const none = timePlanSettingsNoUpdateArgs();
  switch (form.row) {
    case "periods": {
      const periods = form.periods
        .split(",")
        .filter((period) => period !== "") as RecurringTaskPeriod[];
      return {
        ...none,
        periods: change(periods),
        generation_in_advance_days: change(
          daysFor(
            periods,
            current.generation_approach,
            current.generation_in_advance_days,
          ),
        ),
      };
    }
    case "approach":
      return {
        ...none,
        generation_approach: change(form.generationApproach),
        generation_in_advance_days: change(
          daysFor(
            current.periods,
            form.generationApproach,
            current.generation_in_advance_days,
          ),
        ),
        ...planningTaskFor(form.generationApproach, current),
      };
    case "aspects":
      return {
        ...none,
        include_aspects_in_note: change(form.include === "true"),
      };
    case "goals":
      return {
        ...none,
        include_goals_in_note: change(form.include === "true"),
      };
    case "eisen":
      return { ...none, planning_task_eisen: change(form.planningTaskEisen) };
    case "difficulty":
      return {
        ...none,
        planning_task_difficulty: change(form.planningTaskDifficulty),
      };
    case "calendar":
      return {
        ...none,
        ...schedulingParamsUpdateArgs(form),
      };
    case "days-in-advance": {
      const posted = form as unknown as Record<string, number | undefined>;
      return {
        ...none,
        generation_in_advance_days: change(
          Object.fromEntries(
            current.periods.map((period) => [
              period,
              posted[daysField(period)] ??
                current.generation_in_advance_days[period] ??
                DEFAULT_DAYS_IN_ADVANCE,
            ]),
          ),
        ),
      };
    }
  }
}
