import { AppDistribution, AppPlatform, AppShell } from "@jupiter/webapi-client";
import { renderHook } from "@testing-library/react";
import type { ReactNode } from "react";
import { describe, expect, it } from "vitest";

import {
  StrataColumnsContext,
  type StrataColumnsApi,
} from "#/core/infra/component/layout/strata-columns-context";
import { useStrataNewTab } from "#/core/infra/component/layout/use-strata-new-tab";
import { FrontDoorInfoContext } from "#/core/infra/frontdoor-info-context";

function on(appShell: AppShell, phone = false) {
  function Wrapper({ children }: { children: ReactNode }) {
    return (
      <FrontDoorInfoContext.Provider
        value={{
          clientVersion: "1",
          appShell,
          appPlatform: AppPlatform.DESKTOP_MACOS,
          appDistribution: AppDistribution.WEB,
        }}
      >
        <StrataColumnsContext.Provider
          value={{ phone } as unknown as StrataColumnsApi}
        >
          {children}
        </StrataColumnsContext.Provider>
      </FrontDoorInfoContext.Provider>
    );
  }
  return Wrapper;
}

describe("useStrataNewTab", () => {
  it("opens tabs in a browser on a computer only", () => {
    const newTab = (shell: AppShell, phone?: boolean) =>
      renderHook(() => useStrataNewTab(), { wrapper: on(shell, phone) }).result
        .current;

    expect(newTab(AppShell.BROWSER)).toBe(true);
    expect(newTab(AppShell.BROWSER, true)).toBe(false);
    expect(newTab(AppShell.DESKTOP_ELECTRON)).toBe(false);
    expect(newTab(AppShell.PWA)).toBe(false);
  });
});
