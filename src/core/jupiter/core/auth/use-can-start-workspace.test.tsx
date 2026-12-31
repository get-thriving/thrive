import { Hosting } from "@jupiter/webapi-client";
import { renderHook } from "@testing-library/react";
import { useContext, type ReactNode } from "react";
import { describe, expect, it } from "vitest";

import { useCanStartWorkspace } from "#/core/auth/use-can-start-workspace";
import { GlobalPropertiesContext } from "#/core/config-client";

function canStartOn(hosting: Hosting): boolean {
  function Wrapper({ children }: { children: ReactNode }) {
    const defaults = useContext(GlobalPropertiesContext);
    return (
      <GlobalPropertiesContext.Provider value={{ ...defaults, hosting }}>
        {children}
      </GlobalPropertiesContext.Provider>
    );
  }
  return renderHook(() => useCanStartWorkspace(), { wrapper: Wrapper }).result
    .current;
}

describe("useCanStartWorkspace", () => {
  it("starts a workspace wherever sign up is open", () => {
    expect(canStartOn(Hosting.HOSTED_GLOBAL)).toBe(true);
    expect(canStartOn(Hosting.LOCAL)).toBe(true);
  });

  it("does not on a self-hosted instance, which is by invite", () => {
    expect(canStartOn(Hosting.SELF_HOSTED)).toBe(false);
  });
});
