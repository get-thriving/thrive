/** What is wanted of an outcome or an effort, as the WebAPI has it. */
import type { InitiativeMeasure } from "@jupiter/webapi-client";
import {
  InitiativeBigPlanTarget,
  InitiativeMetricTarget,
  InitiativeShareTarget,
  InitiativeSmartListTarget,
  InitiativeTargetSide,
  InitiativeTimesTarget,
} from "@jupiter/webapi-client";
import { z } from "zod";

export type InitiativeTarget = InitiativeMeasure["target"];

const CheckpointsSchema = z.array(
  z.object({ value: z.number(), date: z.string().nullish() }),
);

const InitiativeTargetSchema = z.discriminatedUnion("kind", [
  z.object({
    kind: z.literal(InitiativeMetricTarget.kind.METRIC),
    side: z.nativeEnum(InitiativeTargetSide),
    checkpoints: CheckpointsSchema,
    hold_for_months: z.number().nullish(),
  }),
  z.object({
    kind: z.literal(InitiativeSmartListTarget.kind.SMART_LIST),
    checkpoints: CheckpointsSchema,
  }),
  z.object({
    kind: z.literal(InitiativeShareTarget.kind.SHARE),
    checkpoints: CheckpointsSchema,
  }),
  z.object({
    kind: z.literal(InitiativeTimesTarget.kind.TIMES),
    checkpoints: CheckpointsSchema,
  }),
  z.object({
    kind: z.literal(InitiativeBigPlanTarget.kind.BIG_PLAN),
    date: z.string().nullish(),
  }),
]);

/** A target as a form posts it, which is as JSON in a field of its own. */
export const InitiativeTargetField = z
  .string()
  .transform((json, ctx): InitiativeTarget => {
    try {
      return InitiativeTargetSchema.parse(JSON.parse(json));
    } catch {
      ctx.addIssue({ code: z.ZodIssueCode.custom, message: "Not a target" });
      return z.NEVER;
    }
  });
