import { AppPlatform, AppShell } from "@jupiter/webapi-client";
import { useMediaQuery, useTheme } from "@mui/material";
import { useContext } from "react";

import { bigScreenFor } from "#/core/infra/big-screen";
import { FrontDoorInfoContext } from "#/core/infra/frontdoor-info-context";

export function useBigScreen(): boolean {
  const frontDoorInfo = useContext(FrontDoorInfoContext);
  const theme = useTheme();
  // A desktop browser is wide on the first paint. `useMediaQuery` otherwise
  // starts false and flips after hydration, and the page jumps under a click
  // that was aimed at the first layout.
  const startsWide =
    (frontDoorInfo.appShell === AppShell.BROWSER ||
      frontDoorInfo.appShell === AppShell.PWA) &&
    (frontDoorInfo.appPlatform === AppPlatform.DESKTOP_MACOS ||
      frontDoorInfo.appPlatform === AppPlatform.DESKTOP_WINDOWS ||
      frontDoorInfo.appPlatform === AppPlatform.DESKTOP_LINUX);
  const mediaQuery = useMediaQuery(theme.breakpoints.up("md"), {
    defaultMatches: startsWide,
  });

  return bigScreenFor(
    frontDoorInfo,
    theme.breakpoints.values["md"],
    mediaQuery,
  );
}
