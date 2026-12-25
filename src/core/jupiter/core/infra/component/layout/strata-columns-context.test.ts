import { renderHook } from "@testing-library/react";
import { useContext } from "react";
import { describe, expect, it } from "vitest";

import { StrataColumnsContext } from "#/core/infra/component/layout/strata-columns-context";

describe("StrataColumnsContext", () => {
  it("is absent while the unit layout is off", () => {
    expect(
      renderHook(() => useContext(StrataColumnsContext)).result.current,
    ).toBeNull();
  });
});
