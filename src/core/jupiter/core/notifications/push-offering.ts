import type {
  NotificationsLoadResult,
  PushChannel,
} from "@jupiter/webapi-client";

/** What the instance can push through, for a device to be turned on with. */
export interface PushOffering {
  channels: PushChannel[];
  /** What a browser subscribes with. */
  publicKey: string | null;
}

export function pushOffering(
  notifications: Pick<
    NotificationsLoadResult,
    "channels" | "web_push_public_key"
  >,
): PushOffering {
  return {
    channels: notifications.channels,
    publicKey: notifications.web_push_public_key ?? null,
  };
}
