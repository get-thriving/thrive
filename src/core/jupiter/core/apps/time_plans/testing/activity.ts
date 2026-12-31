// A time plan activity for a test, as the WebAPI sends it (ADR 0027).
import type {
  EntityId,
  EntityLink,
  EntityName,
  TimePlanActivity,
  Timestamp,
} from "@jupiter/webapi-client";
import {
  TimePlanActivityFeasability,
  TimePlanActivityKind,
} from "@jupiter/webapi-client";

/** A must-do activity to finish `target` (an entity link). */
export function anActivity(
  refId: string,
  target: string,
  overrides: Partial<TimePlanActivity> = {},
): TimePlanActivity {
  return {
    ref_id: refId as EntityId,
    version: 1,
    archived: false,
    created_time: "2026-06-01T09:00:00Z" as Timestamp,
    last_modified_time: "2026-06-01T09:00:00Z" as Timestamp,
    name: `Activity ${refId}` as EntityName,
    time_plan_ref_id: "1",
    target: target as EntityLink,
    kind: TimePlanActivityKind.FINISH,
    feasability: TimePlanActivityFeasability.MUST_DO,
    ...overrides,
  };
}
