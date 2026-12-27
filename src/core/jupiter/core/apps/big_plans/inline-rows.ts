/**
 * The rows of a big plan's inline editor (ADR 0029): what each one shows, the
 * fields it posts, and the update it makes of only those fields.
 *
 * A big plan's tasks are not generated, and they take no field of it: its
 * update changes it alone, so there is nothing to sync.
 */
import type { ADate, BigPlan, BigPlanUpdateArgs } from "@jupiter/webapi-client";
import {
  BigPlanStatus,
  Difficulty,
  Eisen,
  Schedulability,
} from "@jupiter/webapi-client";
import { z } from "zod";

import {
  noSchedulingParamsUpdateArgs,
  schedulingParamsUpdateArgs,
} from "#/core/common/scheduling-params-form";

export const BIG_PLAN_ROWS = [
  "name",
  "key",
  "status",
  "life-plan",
  "dependencies",
  "eisen",
  "difficulty",
  "dates",
  "calendar",
] as const;

export type BigPlanRow = (typeof BIG_PLAN_ROWS)[number];

export interface BigPlanLifePlanValue {
  aspect: string;
  chapter: string | null;
  goal: string | null;
}

export interface BigPlanDatesValue {
  actionableDate: ADate | null;
  dueDate: ADate | null;
}

export interface BigPlanCalendarValue {
  schedulability: Schedulability;
  eventDurationMins: number | null;
  eventCount: number | null;
}

/** A way a big plan's status moves on, from where it is. */
export interface BigPlanStatusMove {
  text: string;
  to: BigPlanStatus;
}

const MARK_DONE = { text: "Mark Done", to: BigPlanStatus.DONE };
const MARK_NOT_DONE = { text: "Mark Not Done", to: BigPlanStatus.NOT_DONE };
const BLOCK = { text: "Block", to: BigPlanStatus.BLOCKED };
const STOP = { text: "Stop", to: BigPlanStatus.NOT_STARTED };

/** The moves a big plan has from a status, the one that leads first. */
export function bigPlanStatusMoves(status: BigPlanStatus): BigPlanStatusMove[] {
  switch (status) {
    case BigPlanStatus.NOT_STARTED:
      return [
        MARK_DONE,
        MARK_NOT_DONE,
        { text: "Start", to: BigPlanStatus.IN_PROGRESS },
        BLOCK,
      ];
    case BigPlanStatus.IN_PROGRESS:
      return [MARK_DONE, MARK_NOT_DONE, BLOCK, STOP];
    case BigPlanStatus.BLOCKED:
      return [
        MARK_DONE,
        MARK_NOT_DONE,
        { text: "Restart", to: BigPlanStatus.IN_PROGRESS },
        STOP,
      ];
    case BigPlanStatus.DONE:
    case BigPlanStatus.NOT_DONE:
      return [{ text: "Reactivate", to: BigPlanStatus.NOT_STARTED }];
  }
}

/** What each row shows of a big plan. */
export function bigPlanRowValues(bigPlan: BigPlan) {
  return {
    name: bigPlan.name as string,
    key: bigPlan.is_key,
    status: bigPlan.status,
    lifePlan: {
      aspect: bigPlan.aspect_ref_id,
      chapter: bigPlan.chapter_ref_id ?? null,
      goal: bigPlan.goal_ref_id ?? null,
    } satisfies BigPlanLifePlanValue,
    dependencies: bigPlan.dependency_ref_ids as string[],
    eisen: bigPlan.eisen,
    difficulty: bigPlan.difficulty,
    dates: {
      actionableDate: bigPlan.actionable_date ?? null,
      dueDate: bigPlan.due_date ?? null,
    } satisfies BigPlanDatesValue,
    calendar: {
      schedulability: bigPlan.scheduling_params.schedulability,
      eventDurationMins: bigPlan.scheduling_params.event_duration_mins ?? null,
      eventCount: bigPlan.scheduling_params.event_count ?? null,
    } satisfies BigPlanCalendarValue,
  };
}

/** The fields each row posts. */
export const bigPlanRowFields = {
  name: (name: string) => ({ name }),
  key: (isKey: boolean) => ({ isKey: isKey ? "true" : "false" }),
  status: (status: BigPlanStatus) => ({ status }),
  lifePlan: (value: BigPlanLifePlanValue) => ({
    aspect: value.aspect,
    chapter: value.chapter ?? "",
    goal: value.goal ?? "",
  }),
  dependencies: (refIds: string[]) => ({ dependencyRefIds: refIds.join(",") }),
  eisen: (eisen: Eisen) => ({ eisen }),
  difficulty: (difficulty: Difficulty) => ({ difficulty }),
  dates: (value: BigPlanDatesValue) => ({
    actionableDate: value.actionableDate ?? "",
    dueDate: value.dueDate ?? "",
  }),
  calendar: (value: BigPlanCalendarValue) => ({
    schedulability: value.schedulability,
    schedulingEventDurationMins:
      value.eventDurationMins === null ? "" : String(value.eventDurationMins),
    schedulingEventCount:
      value.eventCount === null ? "" : String(value.eventCount),
  }),
};

/** Why a name would be refused, before it is sent. */
export function bigPlanNameProblem(name: string): string | null {
  return name.trim() === "" ? "A big plan needs a name" : null;
}

/**
 * Why dates would be refused, before they are sent. The WebAPI also keeps
 * them around the milestones, and says so if they would leave one out.
 */
export function bigPlanDatesProblem(value: BigPlanDatesValue): string | null {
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

export const BigPlanRowFormSchema = z.discriminatedUnion("row", [
  z.object({ row: z.literal("name"), name: z.string() }),
  z.object({ row: z.literal("key"), isKey: z.enum(["true", "false"]) }),
  z.object({ row: z.literal("status"), status: z.nativeEnum(BigPlanStatus) }),
  z.object({
    row: z.literal("life-plan"),
    aspect: z.string(),
    chapter: z.string().optional(),
    goal: z.string().optional(),
  }),
  z.object({
    row: z.literal("dependencies"),
    dependencyRefIds: z.string().default(""),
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

export type BigPlanRowForm = z.infer<typeof BigPlanRowFormSchema>;

const NO_CHANGE = { should_change: false } as const;

/** The update that changes nothing of the big plan. */
export function bigPlanNoUpdateArgs(refId: string): BigPlanUpdateArgs {
  return {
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
    dependency_ref_ids: NO_CHANGE,
    ...noSchedulingParamsUpdateArgs(),
  };
}

/**
 * The update a row makes: what it posts changes, nothing else does.
 *
 * Life plan: the aspect, chapter and goal go together, so a chapter or goal
 * of another aspect is never left behind (the WebAPI refuses one).
 */
export function bigPlanRowUpdateArgs(
  refId: string,
  form: BigPlanRowForm,
): BigPlanUpdateArgs {
  const args = bigPlanNoUpdateArgs(refId);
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
    case "dependencies":
      return {
        ...args,
        dependency_ref_ids: {
          should_change: true,
          value: form.dependencyRefIds
            .split(",")
            .map((refId) => refId.trim())
            .filter((refId) => refId !== ""),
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
          value: emptyToNull(form.actionableDate) ?? undefined,
        },
        due_date: {
          should_change: true,
          value: emptyToNull(form.dueDate) ?? undefined,
        },
      };
    case "calendar":
      return { ...args, ...schedulingParamsUpdateArgs(form) };
  }
}
