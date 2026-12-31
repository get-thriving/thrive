import { MetricDirection } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { metricDirectionName } from "#/core/apps/metrics/direction";

describe("metricDirectionName", () => {
  it("names each direction", () => {
    expect(metricDirectionName(MetricDirection.NONE)).toBe("None");
    expect(metricDirectionName(MetricDirection.UP_IS_GOOD)).toBe("Up Is Good");
    expect(metricDirectionName(MetricDirection.DOWN_IS_GOOD)).toBe(
      "Down Is Good",
    );
  });
});
