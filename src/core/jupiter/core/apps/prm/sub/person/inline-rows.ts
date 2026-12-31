/**
 * The rows of a person's inline editor (ADR 0029): what each one shows, the
 * fields it posts, and the update it makes of only those fields.
 *
 * Every row is one call of `person-update`, which changes the person alone:
 * its catch up tasks, and its occasions' tasks, catch up at the next sync.
 * The rows whose fields the tasks copy are `SYNCED_PERSON_ROWS`; a change to
 * one leaves the person waiting to sync.
 */
import type {
  Contact,
  EntityId,
  Person,
  PersonUpdateArgs,
  RecurringTaskDueAtDay,
  RecurringTaskDueAtMonth,
} from "@jupiter/webapi-client";
import {
  Difficulty,
  Eisen,
  RecurringTaskPeriod,
  Schedulability,
} from "@jupiter/webapi-client";
import { z } from "zod";

import {
  noSchedulingParamsUpdateArgs,
  schedulingParamsUpdateArgs,
} from "#/core/common/scheduling-params-form";

export const PERSON_ROWS = [
  "name",
  "circles",
  "catch-up",
  "eisen",
  "difficulty",
  "window",
  "calendar",
] as const;

export type PersonRow = (typeof PERSON_ROWS)[number];

/** The rows whose fields the person's tasks are made from. */
export const SYNCED_PERSON_ROWS: ReadonlySet<PersonRow> = new Set<PersonRow>([
  "name",
  "catch-up",
  "eisen",
  "difficulty",
  "window",
]);

/** How often to catch up with a person, or "none" for never. */
export type PersonCatchUpValue = RecurringTaskPeriod | "none";

/** When in its period a catch up task is actionable from and due at. */
export interface PersonWindowValue {
  actionableFromDay: RecurringTaskDueAtDay | null;
  actionableFromMonth: RecurringTaskDueAtMonth | null;
  dueAtDay: RecurringTaskDueAtDay | null;
  dueAtMonth: RecurringTaskDueAtMonth | null;
}

export interface PersonCalendarValue {
  schedulability: Schedulability;
  eventDurationMins: number | null;
  eventCount: number | null;
}

/** What each row shows of a person, whose name is its contact's. */
export function personRowValues(
  person: Person,
  contact: Contact,
  circleRefIds: Array<EntityId>,
) {
  const params = person.catch_up_params ?? null;
  return {
    name: contact.name as string,
    circles: circleRefIds,
    catchUp: (params?.period ?? "none") as PersonCatchUpValue,
    eisen: params?.eisen ?? Eisen.REGULAR,
    difficulty: params?.difficulty ?? Difficulty.EASY,
    window: {
      actionableFromDay: params?.actionable_from_day ?? null,
      actionableFromMonth: params?.actionable_from_month ?? null,
      dueAtDay: params?.due_at_day ?? null,
      dueAtMonth: params?.due_at_month ?? null,
    } satisfies PersonWindowValue,
    calendar: {
      schedulability: person.scheduling_params.schedulability,
      eventDurationMins: person.scheduling_params.event_duration_mins ?? null,
      eventCount: person.scheduling_params.event_count ?? null,
    } satisfies PersonCalendarValue,
  };
}

const numberField = (value: number | null) =>
  value === null ? "" : String(value);

/** The fields each row posts. */
export const personRowFields = {
  name: (name: string) => ({ name }),
  circles: (circleRefIds: Array<EntityId>) => ({
    circleRefIds: circleRefIds.join(","),
  }),
  catchUp: (period: PersonCatchUpValue) => ({ catchUpPeriod: period }),
  eisen: (eisen: Eisen) => ({ catchUpEisen: eisen }),
  difficulty: (difficulty: Difficulty) => ({ catchUpDifficulty: difficulty }),
  window: (value: PersonWindowValue) => ({
    catchUpActionableFromDay: numberField(value.actionableFromDay),
    catchUpActionableFromMonth: numberField(value.actionableFromMonth),
    catchUpDueAtDay: numberField(value.dueAtDay),
    catchUpDueAtMonth: numberField(value.dueAtMonth),
  }),
  calendar: (value: PersonCalendarValue) => ({
    schedulability: value.schedulability,
    schedulingEventDurationMins: numberField(value.eventDurationMins),
    schedulingEventCount: numberField(value.eventCount),
  }),
};

/** Why a name would be refused, before it is sent. */
export function personNameProblem(name: string): string | null {
  return name.trim() === "" ? "A person needs a name" : null;
}

const emptyToNumber = (value: string | undefined) =>
  value === undefined || value === "" ? null : parseInt(value, 10);

export const PersonRowFormSchema = z.discriminatedUnion("row", [
  z.object({ row: z.literal("name"), name: z.string() }),
  z.object({ row: z.literal("circles"), circleRefIds: z.string().optional() }),
  z.object({
    row: z.literal("catch-up"),
    catchUpPeriod: z.union([
      z.nativeEnum(RecurringTaskPeriod),
      z.literal("none"),
    ]),
  }),
  z.object({ row: z.literal("eisen"), catchUpEisen: z.nativeEnum(Eisen) }),
  z.object({
    row: z.literal("difficulty"),
    catchUpDifficulty: z.nativeEnum(Difficulty),
  }),
  z.object({
    row: z.literal("window"),
    catchUpActionableFromDay: z.string().optional(),
    catchUpActionableFromMonth: z.string().optional(),
    catchUpDueAtDay: z.string().optional(),
    catchUpDueAtMonth: z.string().optional(),
  }),
  z.object({
    row: z.literal("calendar"),
    schedulability: z.nativeEnum(Schedulability),
    schedulingEventDurationMins: z.string().optional(),
    schedulingEventCount: z.string().optional(),
  }),
]);

export type PersonRowForm = z.infer<typeof PersonRowFormSchema>;

const NO_CHANGE = { should_change: false } as const;

const CLEARED = { should_change: true, value: null } as const;

/** The update that changes nothing of a person. */
export function personNoUpdateArgs(refId: string): PersonUpdateArgs {
  return {
    ref_id: refId,
    name: NO_CHANGE,
    circle_ref_ids: NO_CHANGE,
    catch_up_period: NO_CHANGE,
    catch_up_eisen: NO_CHANGE,
    catch_up_difficulty: NO_CHANGE,
    catch_up_actionable_from_day: NO_CHANGE,
    catch_up_actionable_from_month: NO_CHANGE,
    catch_up_due_at_day: NO_CHANGE,
    catch_up_due_at_month: NO_CHANGE,
    ...noSchedulingParamsUpdateArgs(),
  };
}

/**
 * The update a row makes: what it posts changes, nothing else does.
 *
 * A new period clears the window, whose days belong to the old one; no
 * period stops the catch ups, and the rest of their params with them. The
 * window goes together, as the WebAPI checks it together.
 */
export function personRowUpdateArgs(
  refId: string,
  form: PersonRowForm,
): PersonUpdateArgs {
  const args = personNoUpdateArgs(refId);

  switch (form.row) {
    case "name":
      return { ...args, name: { should_change: true, value: form.name } };
    case "circles":
      return {
        ...args,
        circle_ref_ids: {
          should_change: true,
          value: (form.circleRefIds ?? "")
            .split(",")
            .filter((refId) => refId !== ""),
        },
      };
    case "catch-up":
      return {
        ...args,
        catch_up_period: {
          should_change: true,
          value: form.catchUpPeriod === "none" ? null : form.catchUpPeriod,
        },
        catch_up_actionable_from_day: CLEARED,
        catch_up_actionable_from_month: CLEARED,
        catch_up_due_at_day: CLEARED,
        catch_up_due_at_month: CLEARED,
      };
    case "eisen":
      return {
        ...args,
        catch_up_eisen: { should_change: true, value: form.catchUpEisen },
      };
    case "difficulty":
      return {
        ...args,
        catch_up_difficulty: {
          should_change: true,
          value: form.catchUpDifficulty,
        },
      };
    case "window":
      return {
        ...args,
        catch_up_actionable_from_day: {
          should_change: true,
          value: emptyToNumber(form.catchUpActionableFromDay),
        },
        catch_up_actionable_from_month: {
          should_change: true,
          value: emptyToNumber(form.catchUpActionableFromMonth),
        },
        catch_up_due_at_day: {
          should_change: true,
          value: emptyToNumber(form.catchUpDueAtDay),
        },
        catch_up_due_at_month: {
          should_change: true,
          value: emptyToNumber(form.catchUpDueAtMonth),
        },
      };
    case "calendar":
      return { ...args, ...schedulingParamsUpdateArgs(form) };
  }
}
