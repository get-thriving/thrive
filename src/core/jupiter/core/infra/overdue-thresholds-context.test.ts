import { renderHook } from "@testing-library/react";
import { useContext } from "react";
import { describe, expect, it } from "vitest";

import { OverdueThresholdsContext } from "#/core/infra/overdue-thresholds-context";

describe("OverdueThresholdsContext", () => {
  it("marks a task overdue more strongly the longer it is late", () => {
    const { result } = renderHook(() => useContext(OverdueThresholdsContext));

    expect(result.current).toEqual({
      overdueInfoDays: 1,
      overdueWarningDays: 2,
      overdueDangerDays: 3,
    });
  });
});
