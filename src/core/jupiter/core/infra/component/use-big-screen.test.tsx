import { AppDistribution, AppPlatform, AppShell } from "@jupiter/webapi-client";
import { ThemeProvider } from "@mui/material";
import { renderHook } from "@testing-library/react";
import type { ReactNode } from "react";
import { describe, expect, it } from "vitest";

import { buildStrataTheme } from "#/core/infra/component/strata-theme";
import { useBigScreen } from "#/core/infra/component/use-big-screen";
import { FrontDoorInfoContext } from "#/core/infra/frontdoor-info-context";

function on(appShell: AppShell, appPlatform: AppPlatform) {
  function Wrapper({ children }: { children: ReactNode }) {
    return (
      <ThemeProvider theme={buildStrataTheme()}>
        <FrontDoorInfoContext.Provider
          value={{
            clientVersion: "1",
            appShell,
            appPlatform,
            appDistribution: AppDistribution.WEB,
          }}
        >
          {children}
        </FrontDoorInfoContext.Provider>
      </ThemeProvider>
    );
  }
  return Wrapper;
}

describe("useBigScreen", () => {
  it("lays a tablet out big and a phone small", () => {
    const big = (shell: AppShell, platform: AppPlatform) =>
      renderHook(() => useBigScreen(), { wrapper: on(shell, platform) }).result
        .current;

    expect(big(AppShell.BROWSER, AppPlatform.TABLET_IOS)).toBe(true);
    expect(big(AppShell.BROWSER, AppPlatform.MOBILE_ANDROID)).toBe(false);
    expect(big(AppShell.MOBILE_CAPACITOR, AppPlatform.TABLET_IOS)).toBe(false);
  });
});
