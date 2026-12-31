// Shows a component as on a phone, where `useBigScreen` is false (ADR 0027).
import { AppDistribution, AppPlatform, AppShell } from "@jupiter/webapi-client";
import type { ReactNode } from "react";

import { FrontDoorInfoContext } from "#/core/infra/frontdoor-info-context";

export function OnAPhone(props: { children: ReactNode }) {
  return (
    <FrontDoorInfoContext.Provider
      value={{
        clientVersion: "1",
        appShell: AppShell.BROWSER,
        appPlatform: AppPlatform.MOBILE_IOS,
        appDistribution: AppDistribution.WEB,
        initialWindowWidth: undefined,
      }}
    >
      {props.children}
    </FrontDoorInfoContext.Provider>
  );
}
