import { renderHook } from "@testing-library/react";
import { useContext } from "react";
import { describe, expect, it } from "vitest";

import { StrataSectionFormContext } from "#/core/infra/component/strata-section-form-context";

describe("StrataSectionFormContext", () => {
  it("names no form where the controls are in the section", () => {
    expect(
      renderHook(() => useContext(StrataSectionFormContext)).result.current,
    ).toBeNull();
  });
});
