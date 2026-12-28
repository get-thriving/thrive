import type { TimeEventInDayBlock } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { ARCHIVE_TIME_EVENT } from "#/core/apps/time_plans/store/mutations/time-event";
import {
  createTimePlanStore,
  seedTimePlanSource,
  selectTimePlanEntities,
} from "#/core/apps/time_plans/store/store";

const MODIFIED = "2026-09-14T10:00:00Z";

function entities() {
  return selectTimePlanEntities(
    seedTimePlanSource(createTimePlanStore(), "activity", {
      timeEventBlocks: [
        {
          ref_id: "30",
          version: 1,
          archived: false,
          start_date: "2026-09-14",
          start_time_in_day: "08:00",
          duration_mins: 30,
          buffer_before_mins: 5,
          buffer_after_mins: null,
        } as TimeEventInDayBlock,
      ],
    }),
  );
}

describe("ARCHIVE_TIME_EVENT", () => {
  it("archives the editor's event right away", () => {
    const args = { refId: "30", modifiedTime: MODIFIED };

    expect(
      ARCHIVE_TIME_EVENT.applyOptimistic(entities(), args).timeEventBlocks[
        "30"
      ],
    ).toMatchObject({ archived: true, archived_time: MODIFIED });
  });
});
