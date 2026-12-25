import { TimePlanActivityKind } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  compareTimePlanActivityKind,
  timePlanActivityKindIcon,
  timePlanActivityKindName,
} from "#/core/apps/time_plans/sub/activity/kind";

describe("time plan activity kinds", () => {
  it("names each kind and gives it an icon", () => {
    expect(timePlanActivityKindName(TimePlanActivityKind.FINISH)).toBe(
      "Finish",
    );
    expect(timePlanActivityKindName(TimePlanActivityKind.MAKE_PROGRESS)).toBe(
      "Make Progress",
    );
    expect(timePlanActivityKindIcon(TimePlanActivityKind.FINISH)).toBe("🏁");
    expect(timePlanActivityKindIcon(TimePlanActivityKind.MAKE_PROGRESS)).toBe(
      "📈",
    );
  });

  it("orders finishing before making progress", () => {
    expect(
      [TimePlanActivityKind.MAKE_PROGRESS, TimePlanActivityKind.FINISH].sort(
        compareTimePlanActivityKind,
      ),
    ).toEqual([
      TimePlanActivityKind.FINISH,
      TimePlanActivityKind.MAKE_PROGRESS,
    ]);
  });
});
