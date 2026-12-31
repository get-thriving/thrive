import { Alert, Button, Box, styled } from "@mui/material";
import { DateTime } from "luxon";
import { useContext, useState } from "react";
import { Link } from "react-router";

import { GlobalPropertiesContext } from "#/core/config-client";
import { useHydrated } from "#/core/infra/component/use-hidrated";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import { licenseBanner } from "#/core/licensing/access";
import { isInGlobalHosting } from "#/core/hosting";
import { isUserAdminAvailable } from "#/core/users/root";

/**
 * Tells the user where they stand with their license: the trial running down,
 * the grace after a license, or no license. It is out of the way, and the user
 * can dismiss it until the next time the page is loaded.
 */
export function LicenseBanner() {
  const topLevelInfo = useContext(TopLevelInfoContext);
  const globalProperties = useContext(GlobalPropertiesContext);
  const hydrated = useHydrated();
  const [dismissed, setDismissed] = useState(false);

  // It says days, which depend on the clock of whoever is looking: so it is
  // left to the browser, and the server draws nothing.
  if (dismissed || !hydrated) {
    return null;
  }

  const banner = licenseBanner(topLevelInfo.access, DateTime.now(), {
    onInstance: !isInGlobalHosting(globalProperties.hosting),
    isAdmin: isUserAdminAvailable(topLevelInfo.user, globalProperties),
  });
  if (banner === null) {
    return null;
  }

  return (
    <FloatingBox>
      <Alert
        id="license-banner"
        severity={banner.severity}
        onClose={() => setDismissed(true)}
        action={
          banner.manageLink === undefined ? undefined : (
            <Button
              id="license-banner-manage"
              color="inherit"
              size="small"
              component={Link}
              to={banner.manageLink}
            >
              License
            </Button>
          )
        }
      >
        {banner.text}
      </Alert>
    </FloatingBox>
  );
}

const FloatingBox = styled(Box)(({ theme }) => ({
  position: "fixed",
  bottom: 0,
  right: 0,
  maxWidth: "26rem",
  margin: "1rem",
  zIndex: theme.zIndex.snackbar,
}));
