import { useContext, useEffect } from "react";
import { useNavigate } from "react-router";

import { hasShellFeature, ShellFeature } from "#/core/frontdoor";
import { FrontDoorInfoContext } from "#/core/infra/frontdoor-info-context";
import { onNativePushTap } from "#/core/notifications/native-push";

const HOME = "/app/workspace";

/**
 * Goes to the page a notification is about, once it is tapped in the mobile app
 * (ADR 0032). In a browser the service worker does. It shows nothing.
 */
export function PushTapOpener() {
  const frontDoor = useContext(FrontDoorInfoContext);
  const navigate = useNavigate();
  const hasPushes = hasShellFeature(frontDoor, ShellFeature.PUSH_NOTIFICATIONS);

  useEffect(() => {
    if (!hasPushes) {
      return;
    }
    return onNativePushTap((path) => {
      const url = urlWithinThrive(path);
      // What may be half written on that very page stays.
      if (url.pathname !== window.location.pathname) {
        void navigate(url.pathname + url.search);
      }
    });
  }, [hasPushes, navigate]);

  return null;
}

/** A page of ours, whatever the push says. */
function urlWithinThrive(path: unknown): URL {
  const home = new URL(HOME, window.location.origin);
  try {
    const url = new URL(typeof path === "string" ? path : HOME, home);
    return url.origin === home.origin ? url : home;
  } catch {
    return home;
  }
}
