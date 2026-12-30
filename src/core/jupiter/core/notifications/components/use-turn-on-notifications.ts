import { useCallback, useContext, useEffect, useState } from "react";
import { useFetcher } from "react-router";

import type {
  NoErrorNoData,
  SomeErrorNoData,
} from "#/core/infra/action-result";
import { FrontDoorInfoContext } from "#/core/infra/frontdoor-info-context";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import { pushSupport, subscribeToPush } from "#/core/notifications/push";
import { pushAddressMark } from "#/core/notifications/push-address-mark";
import type { PushOffering } from "#/core/notifications/push-offering";
import { PushSupport } from "#/core/notifications/push-support";

interface TurnOnNotificationsOptions {
  offering: PushOffering;
  /** Called once they are on. */
  onTurnedOn?: () => void;
}

interface TurningOnNotifications {
  /** Whether they can be turned on here, or undefined until the page can tell. */
  canTurnOn: boolean | undefined;
  /** Why they can't, for the person to do something about. */
  whyNot?: string;
  /** What went wrong the last time. */
  problem?: string;
  /** Whether they are being turned on. */
  busy: boolean;
  /** Turns them on. It has to come from a click, or browsers don't ask. */
  turnOn: () => Promise<void>;
}

/** Turns notifications on for the device the page is open on (ADR 0032). */
export function useTurnOnNotifications(
  options: TurnOnNotificationsOptions,
): TurningOnNotifications {
  const { offering, onTurnedOn } = options;
  const frontDoor = useContext(FrontDoorInfoContext);
  const { user } = useContext(TopLevelInfoContext);
  const fetcher = useFetcher<NoErrorNoData | SomeErrorNoData>();
  // Only the device can tell, so the server draws nothing of this.
  const [support, setSupport] = useState<PushSupport>();
  const [subscribing, setSubscribing] = useState(false);
  const [problem, setProblem] = useState<string>();

  const checkSupport = useCallback(async () => {
    setSupport(await pushSupport(frontDoor, offering));
  }, [frontDoor, offering]);
  useEffect(() => {
    // Again when they are back, as they may have been to the settings meanwhile.
    function check() {
      if (document.visibilityState === "visible") {
        checkSupport().catch((error: unknown) =>
          console.error("Could not tell if pushes are supported", error),
        );
      }
    }

    check();
    document.addEventListener("visibilitychange", check);
    return () => document.removeEventListener("visibilitychange", check);
  }, [checkSupport]);

  const isOn =
    fetcher.state === "idle" && fetcher.data?.theType === "no-error-no-data";
  useEffect(() => {
    if (isOn) {
      onTurnedOn?.();
    }
  }, [isOn, onTurnedOn]);

  async function turnOn() {
    setSubscribing(true);
    setProblem(undefined);
    const subscribed = await subscribeToPush(frontDoor, offering);
    setSubscribing(false);
    await checkSupport();

    switch (subscribed.outcome) {
      case "subscribed":
        fetcher.submit(
          {
            intent: "turn-on",
            pushAddress: subscribed.pushAddress,
            mark: await pushAddressMark(user.ref_id, subscribed.pushAddress),
          },
          {
            method: "post",
            action: "/app/workspace/core/notifications/this-device",
          },
        );
        break;
      case "not-allowed":
        setProblem("Thrive was not allowed to show notifications.");
        break;
      case "failed":
        setProblem("Notifications could not be turned on. Try again?");
        break;
    }
  }

  // Such as a push service we don't know, which is about the address.
  const refused =
    fetcher.state === "idle" && fetcher.data?.theType === "some-error-no-data"
      ? (fetcher.data.globalError ?? Object.values(fetcher.data.fieldErrors)[0])
      : undefined;

  return {
    canTurnOn:
      support === undefined ? undefined : support === PushSupport.READY,
    whyNot:
      support === undefined || support === PushSupport.READY
        ? undefined
        : whyNotSupported(support),
    problem: problem ?? refused,
    busy: subscribing || fetcher.state !== "idle",
    turnOn,
  };
}

function whyNotSupported(
  support: Exclude<PushSupport, PushSupport.READY>,
): string {
  switch (support) {
    case PushSupport.BLOCKED:
      return "Notifications from Thrive are blocked in this browser. Allow them for this site in the browser's settings, then come back here.";
    case PushSupport.NEEDS_HOME_SCREEN:
      return "To get notifications here, add Thrive to your Home Screen first: tap Share, then Add to Home Screen, and open it from there.";
    case PushSupport.BLOCKED_IN_APP:
      return "Notifications from Thrive are turned off on this device. Allow them for Thrive in the device's settings, then come back here.";
    case PushSupport.OUTDATED_APP:
      return "This version of the app can't show notifications. Update it, then come back here.";
    case PushSupport.NOT_IN_APP:
      return "The app can't show notifications yet. You can turn them on in a browser.";
    case PushSupport.NONE:
      return "This browser can't show notifications.";
  }
}
