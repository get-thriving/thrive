/**
 * Removing an activity's time event from the time plan view. Its other
 * changes save on the time block's own page (ADR 0029).
 */
import type {
  TimeEventInDayBlock,
  TimeEventInDayBlockArchiveResult,
} from "@jupiter/webapi-client";

import type { TimePlanMutation } from "#/core/apps/time_plans/store/mutation";

export interface ArchiveTimeEventArgs {
  refId: string;
  // When the edit was made, standing in for the server's archival time until
  // the result arrives.
  modifiedTime: string;
}

export const ARCHIVE_TIME_EVENT: TimePlanMutation<
  ArchiveTimeEventArgs,
  Pick<TimeEventInDayBlockArchiveResult, "archived_time_event_in_day_block">
> = {
  action: "/app/workspace/apps/time-plans/mutations/archive-time-event",
  toFormFields: (args) => ({ timeEventRefId: args.refId }),
  applyOptimistic: (entities, args) => {
    const block = entities.timeEventBlocks[args.refId];
    if (block === undefined) {
      return entities;
    }
    const updated: TimeEventInDayBlock = {
      ...block,
      archived: true,
      archived_time: args.modifiedTime,
      last_modified_time: args.modifiedTime,
    };
    return {
      ...entities,
      timeEventBlocks: { ...entities.timeEventBlocks, [args.refId]: updated },
    };
  },
  toDelta: (result) => ({
    timeEventBlocks: [result.archived_time_event_in_day_block],
  }),
};
