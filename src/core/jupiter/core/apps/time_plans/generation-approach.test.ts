import { TimePlanGenerationApproach } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { approachName } from "#/core/apps/time_plans/generation-approach";

describe("approachName", () => {
  it("names each approach, shorter when asked", () => {
    expect(
      approachName(TimePlanGenerationApproach.BOTH_PLAN_AND_TASK, false),
    ).toBe("Both Plan and Task");
    expect(
      approachName(TimePlanGenerationApproach.BOTH_PLAN_AND_TASK, true),
    ).toBe("Both");
    expect(approachName(TimePlanGenerationApproach.ONLY_PLAN, false)).toBe(
      "Only Plan",
    );
    expect(approachName(TimePlanGenerationApproach.ONLY_PLAN, true)).toBe(
      "Plan",
    );
    expect(approachName(TimePlanGenerationApproach.NONE, false)).toBe("None");
    expect(approachName(TimePlanGenerationApproach.NONE, true)).toBe("None");
  });
});
