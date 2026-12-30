import { Alert, Button, Typography } from "@mui/material";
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

interface TurnOnNotificationsProps {
  /** What the browser subscribes with. */
  publicKey: string;
  /** Called once they are on. */
  onTurnedOn?: () => void;
}

/**
 * The button that turns notifications on for the device the page is open on, or
 * why it can't have them (ADR 0032).
 */
export function TurnOnNotifications(props: TurnOnNotificationsProps) {
  const { publicKey, onTurnedOn } = props;
  const frontDoor = useContext(FrontDoorInfoContext);
  const { user } = useContext(TopLevelInfoContext);
  const fetcher = useFetcher<NoErrorNoData | SomeErrorNoData>();
  // Only the browser can tell, so the server draws nothing of this.
  const [support, setSupport] = useState<WebPushSupport>();
  const [subscribing, setSubscribing] = useState(false);
  const [problem, setProblem] = useState<string>();

  useEffect(() => {
    setSupport(webPushSupport(frontDoor));
  }, [frontDoor]);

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
  const warning = problem ?? refused;

  if (support === undefined) {
    return null;
  }
  if (support !== WebPushSupport.READY) {
    return <Typography variant="body2">{whyNotSupported(support)}</Typography>;
  }

  return (
    <>
      {warning && <Alert severity="warning">{warning}</Alert>}
      <Button
        variant="contained"
        disabled={subscribing || fetcher.state !== "idle"}
        onClick={() => void turnOn()}
      >
        Turn on notifications
      </Button>
    </>
  );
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
