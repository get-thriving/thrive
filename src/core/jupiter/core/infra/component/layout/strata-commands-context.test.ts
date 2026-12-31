import { renderHook } from "@testing-library/react";
import { useContext } from "react";
import { describe, expect, it } from "vitest";

import { StrataCommandsContext } from "#/core/infra/component/layout/strata-commands-context";

describe("StrataCommandsContext", () => {
  it("has nowhere to register outside the columns", () => {
    expect(
      renderHook(() => useContext(StrataCommandsContext)).result.current,
    ).toBeNull();
  });
});
