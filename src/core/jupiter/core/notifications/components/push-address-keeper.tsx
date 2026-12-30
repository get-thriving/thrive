import { JupiterNotificationsBackend } from "@jupiter/webapi-client";
import { useContext, useEffect } from "react";
import { useFetcher } from "react-router";

import { GlobalPropertiesContext } from "#/core/config-client";
import { FrontDoorInfoContext } from "#/core/infra/frontdoor-info-context";
import { pushAddressMark } from "#/core/notifications/push-address-mark";
import { currentWebPushAddress } from "#/core/notifications/web-push";

interface PushAddressKeeperProps {
  userRefId: string;
  /** The mark of the address the WebAPI was last told of, if any. */
  lastMark?: string;
}

/**
 * Tells the WebAPI when this browser gets its pushes somewhere new: it moved, or
 * someone signed in on it (ADR 0032). It turns nothing on, and shows nothing.
 */
export function PushAddressKeeper(props: PushAddressKeeperProps) {
  const { userRefId, lastMark } = props;
  const { notificationsBackend } = useContext(GlobalPropertiesContext);
  const frontDoor = useContext(FrontDoorInfoContext);
  const { submit } = useFetcher();

  useEffect(() => {
    if (notificationsBackend !== JupiterNotificationsBackend.PUSH) {
      return;
    }
    let cancelled = false;

    async function tellIfNew() {
      const pushAddress = await currentWebPushAddress(frontDoor);
      if (pushAddress === undefined) {
        return;
      }
      const mark = await pushAddressMark(userRefId, pushAddress);
      if (!cancelled && mark !== lastMark) {
        await submit(
          { intent: "reconnect", pushAddress, mark },
          {
            method: "post",
            action: "/app/workspace/core/notifications/this-device",
          },
        );
      }
    }

    tellIfNew().catch((error: unknown) =>
      console.error("Could not check the push address", error),
    );
    return () => {
      cancelled = true;
    };
  }, [frontDoor, lastMark, notificationsBackend, submit, userRefId]);

  return null;
}
