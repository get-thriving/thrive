import { renderHook } from "@testing-library/react";
import { useContext } from "react";
import { describe, expect, it } from "vitest";

import { StrataHeaderLendContext } from "#/core/infra/component/strata-header-lend-context";

describe("StrataHeaderLendContext", () => {
  it("lends no header outside a column's own content", () => {
    expect(
      renderHook(() => useContext(StrataHeaderLendContext)).result.current,
    ).toBe(false);
  });
});
