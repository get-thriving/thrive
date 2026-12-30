import { useContext, useEffect, useState } from "react";
import { useFetcher } from "react-router";

import type {
  NoErrorNoData,
  SomeErrorNoData,
} from "#/core/infra/action-result";
import { FrontDoorInfoContext } from "#/core/infra/frontdoor-info-context";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import { pushAddressMark } from "#/core/notifications/push-address-mark";
import {
  subscribeToWebPush,
  WebPushSupport,
  webPushSupport,
} from "#/core/notifications/web-push";

interface TurnOnNotificationsOptions {
  /** What the browser subscribes with, or null if there is no web push. */
  publicKey: string | null;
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
  const { publicKey, onTurnedOn } = options;
  const frontDoor = useContext(FrontDoorInfoContext);
  const { user } = useContext(TopLevelInfoContext);
  const fetcher = useFetcher<NoErrorNoData | SomeErrorNoData>();
  // Only the browser can tell, so the server draws nothing of this.
  const [support, setSupport] = useState<WebPushSupport>();
  const [subscribing, setSubscribing] = useState(false);
  const [problem, setProblem] = useState<string>();

  useEffect(() => {
    setSupport(
      publicKey === null ? WebPushSupport.NONE : webPushSupport(frontDoor),
    );
  }, [frontDoor, publicKey]);

  const isOn =
    fetcher.state === "idle" && fetcher.data?.theType === "no-error-no-data";
  useEffect(() => {
    if (isOn) {
      onTurnedOn?.();
    }
  }, [isOn, onTurnedOn]);

  async function turnOn() {
    if (publicKey === null) {
      return;
    }
    setSubscribing(true);
    setProblem(undefined);
    const subscribed = await subscribeToWebPush(publicKey);
    setSubscribing(false);
    setSupport(webPushSupport(frontDoor));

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
        setProblem("Your browser was not allowed to show notifications.");
        break;
      case "failed":
        setProblem("Your browser could not turn notifications on. Try again?");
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
      support === undefined ? undefined : support === WebPushSupport.READY,
    whyNot:
      support === undefined || support === WebPushSupport.READY
        ? undefined
        : whyNotSupported(support),
    problem: problem ?? refused,
    busy: subscribing || fetcher.state !== "idle",
    turnOn,
  };
}

function whyNotSupported(
  support: Exclude<WebPushSupport, WebPushSupport.READY>,
): string {
  switch (support) {
    case WebPushSupport.BLOCKED:
      return "Notifications from Thrive are blocked in this browser. Allow them for this site in the browser's settings, then come back here.";
    case WebPushSupport.NEEDS_HOME_SCREEN:
      return "To get notifications here, add Thrive to your Home Screen first: tap Share, then Add to Home Screen, and open it from there.";
    case WebPushSupport.IN_AN_APP:
      return "The app can't show notifications yet. You can turn them on in a browser.";
    case WebPushSupport.NONE:
      return "This browser can't show notifications.";
  }
}
