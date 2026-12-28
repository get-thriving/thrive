import type {
  LifePlanLoadEvalSettingsResult,
  LifePlanUpdateEvalSettingsArgs,
} from "@jupiter/webapi-client";
import {
  Difficulty,
  Eisen,
  LifePlanEvalApproach,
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
 * The rows of the life plan's eval settings (ADR 0029). They save through
 * the eval settings' update, which makes the eval tasks there and then, so
 * there is nothing to sync. That update checks the fields against each
 * other, so a row that changes the periods or the approach also sends the
 * days in advance and the eval task's params that go with it.
 */

/** The periods a life plan may be evaluated over. */
export const EVAL_PERIODS = [
  RecurringTaskPeriod.MONTHLY,
  RecurringTaskPeriod.QUARTERLY,
  RecurringTaskPeriod.YEARLY,
] as const;

export type EvalPeriod = (typeof EVAL_PERIODS)[number];

export function isEvalPeriod(
  period: RecurringTaskPeriod,
): period is EvalPeriod {
  return (EVAL_PERIODS as readonly RecurringTaskPeriod[]).includes(period);
}

/** How many days ahead a period's eval task is made, when it is new. */
export const DEFAULT_DAYS_IN_ADVANCE = 1;

const daysField = (period: RecurringTaskPeriod) =>
  `daysInAdvance${period.charAt(0).toUpperCase()}${period.slice(1)}`;

export const EvalSettingsRowFormSchema = z.discriminatedUnion("row", [
  z.object({ row: z.literal("eval-periods"), periods: z.string().default("") }),
  z.object({
    row: z.literal("eval-approach"),
    evalApproach: z.nativeEnum(LifePlanEvalApproach),
  }),
  z.object({ row: z.literal("eisen"), evalTaskEisen: z.nativeEnum(Eisen) }),
  z.object({
    row: z.literal("difficulty"),
    evalTaskDifficulty: z.nativeEnum(Difficulty),
  }),
  z.object({ row: z.literal("calendar"), ...SchedulingParamsFormFields }),
  z.object({
    row: z.literal("days-in-advance"),
    ...Object.fromEntries(
      EVAL_PERIODS.map((period) => [
        daysField(period),
        z.coerce.number().int().min(0).optional(),
      ]),
    ),
  }),
]);

export type EvalSettingsRowForm = z.infer<typeof EvalSettingsRowFormSchema>;

export interface EvalSettingsValues {
  periods: RecurringTaskPeriod[];
  approach: LifePlanEvalApproach;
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

/** What each row shows, from the eval settings as loaded. */
export function evalSettingsValues(
  settings: LifePlanLoadEvalSettingsResult,
): EvalSettingsValues {
  const scheduling = settings.eval_task_scheduling_params;
  return {
    periods: settings.eval_periods.filter(isEvalPeriod),
    approach: settings.eval_approach,
    eisen: settings.eval_task_gen_params?.eisen ?? Eisen.IMPORTANT,
    difficulty: settings.eval_task_gen_params?.difficulty ?? Difficulty.EASY,
    calendar: {
      schedulability:
        scheduling?.schedulability ?? Schedulability.NOT_SCHEDULABLE,
      eventDurationMins: scheduling?.event_duration_mins ?? null,
      eventCount: scheduling?.event_count ?? null,
    },
    daysInAdvance: settings.eval_task_generation_in_advance_days,
  };
}

const numberField = (value: number | null | undefined) =>
  value === null || value === undefined ? "" : String(value);

/** How each row posts its value. */
export const evalSettingsRowFields = {
  periods: (value: RecurringTaskPeriod[]) => ({ periods: value.join(",") }),
  approach: (value: LifePlanEvalApproach) => ({ evalApproach: value }),
  eisen: (value: Eisen) => ({ evalTaskEisen: value }),
  difficulty: (value: Difficulty) => ({ evalTaskDifficulty: value }),
  calendar: (value: EvalSettingsValues["calendar"]) => ({
    schedulability: value.schedulability,
    schedulingEventDurationMins: numberField(value.eventDurationMins),
    schedulingEventCount: numberField(value.eventCount),
  }),
  daysInAdvance: (value: EvalSettingsValues["daysInAdvance"]) =>
    Object.fromEntries(
      EVAL_PERIODS.map((period) => [
        daysField(period),
        numberField(value[period]),
      ]),
    ),
};

/** Why the periods would be refused, before they are sent. */
export function evalPeriodsProblem(
  periods: RecurringTaskPeriod[],
): string | null {
  return periods.length === 0 ? "Pick a period to evaluate" : null;
}

/** Why the days in advance would be refused, before they are sent. */
export function evalDaysInAdvanceProblem(
  value: EvalSettingsValues["daysInAdvance"],
): string | null {
  return Object.values(value).some((days) => days === null)
    ? "Each period needs its days in advance"
    : null;
}

const keep = { should_change: false } as const;
const change = <T>(value: T) => ({ should_change: true, value });

/** The update that changes nothing. */
export function evalSettingsNoUpdateArgs(): LifePlanUpdateEvalSettingsArgs {
  return {
    eval_periods: keep,
    eval_approach: keep,
    eval_task_eisen: keep,
    eval_task_difficulty: keep,
    eval_task_generation_in_advance_days: keep,
    ...noSchedulingParamsUpdateArgs(),
  };
}

/** The days in advance for these periods, keeping those already set. */
function daysFor(
  periods: RecurringTaskPeriod[],
  current: Partial<Record<RecurringTaskPeriod, number>>,
): Record<string, number> {
  return Object.fromEntries(
    periods.map((period) => [
      period,
      current[period] ?? DEFAULT_DAYS_IN_ADVANCE,
    ]),
  );
}

/** The update a row makes, given the eval settings as they are now. */
export function evalSettingsRowUpdateArgs(
  current: LifePlanLoadEvalSettingsResult,
  form: EvalSettingsRowForm,
): LifePlanUpdateEvalSettingsArgs {
  const none = evalSettingsNoUpdateArgs();
  const days = current.eval_task_generation_in_advance_days;
  switch (form.row) {
    case "eval-periods": {
      const periods = form.periods
        .split(",")
        .filter((period) => period !== "") as RecurringTaskPeriod[];
      return {
        ...none,
        eval_periods: change(periods),
        eval_task_generation_in_advance_days: change(
          current.eval_approach === LifePlanEvalApproach.NONE
            ? {}
            : daysFor(periods, days),
        ),
      };
    }
    case "eval-approach": {
      if (form.evalApproach === LifePlanEvalApproach.NONE) {
        return {
          ...none,
          eval_approach: change(form.evalApproach),
          eval_task_generation_in_advance_days: change({}),
          eval_task_eisen: change(null),
          eval_task_difficulty: change(null),
        };
      }
      // A task needs a period: with none picked it starts with them all.
      const kept = current.eval_periods.filter(isEvalPeriod);
      const periods = kept.length > 0 ? kept : [...EVAL_PERIODS];
      return {
        ...none,
        eval_approach: change(form.evalApproach),
        eval_periods: change(periods),
        eval_task_generation_in_advance_days: change(daysFor(periods, days)),
        eval_task_eisen: change(
          current.eval_task_gen_params?.eisen ?? Eisen.IMPORTANT,
        ),
        eval_task_difficulty: change(
          current.eval_task_gen_params?.difficulty ?? Difficulty.EASY,
        ),
      };
    }
    case "eisen":
      return { ...none, eval_task_eisen: change(form.evalTaskEisen) };
    case "difficulty":
      return { ...none, eval_task_difficulty: change(form.evalTaskDifficulty) };
    case "calendar":
      return { ...none, ...schedulingParamsUpdateArgs(form) };
    case "days-in-advance": {
      const posted = form as unknown as Record<string, number | undefined>;
      return {
        ...none,
        eval_task_generation_in_advance_days: change(
          Object.fromEntries(
            current.eval_periods
              .filter(isEvalPeriod)
              .map((period) => [
                period,
                posted[daysField(period)] ??
                  days[period] ??
                  DEFAULT_DAYS_IN_ADVANCE,
              ]),
          ),
        ),
      };
    }
  }
}
