import type { DeviceNotifications } from "@jupiter/webapi-client";

/** Whether a device gets nudges now: they are on, and there is somewhere to send them. */
export function isNotified(
  device: Pick<DeviceNotifications, "is_on" | "is_connected">,
): boolean {
  return device.is_on && device.is_connected;
}
