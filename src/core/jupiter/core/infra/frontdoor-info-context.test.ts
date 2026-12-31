import { AppShell } from "@jupiter/webapi-client";
import { renderHook } from "@testing-library/react";
import { useContext } from "react";
import { describe, expect, it } from "vitest";

import { FrontDoorInfoContext } from "#/core/infra/frontdoor-info-context";

describe("FrontDoorInfoContext", () => {
  it("is a desktop browser until the front door says otherwise", () => {
    const { result } = renderHook(() => useContext(FrontDoorInfoContext));

    expect(result.current.appShell).toBe(AppShell.BROWSER);
    expect(result.current.initialWindowWidth).toBeUndefined();
  });
});
