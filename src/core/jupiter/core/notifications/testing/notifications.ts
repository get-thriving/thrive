// The nudges of a user for a test, as the WebAPI sends them (ADR 0027).
import {
  type DeviceNotifications,
  type EntityId,
  NotificationKind,
  type NotificationSettings,
  type Timestamp,
} from "@jupiter/webapi-client";

/** The times a user starts with. */
export function aNotificationSettings(
  overrides: Partial<NotificationSettings> = {},
): NotificationSettings {
  return {
    ref_id: "1" as EntityId,
    version: 1,
    archived: false,
    created_time: "2026-01-02T09:00:00Z" as Timestamp,
    last_modified_time: "2026-01-02T09:00:00Z" as Timestamp,
    user_ref_id: "1",
    habits_of_the_day_time: "19:00",
    streak_last_call_time: "21:30",
    ...overrides,
  };
}

/** Device 1, which gets all of them. */
export function aNotifiedDevice(
  overrides: Partial<DeviceNotifications> = {},
): DeviceNotifications {
  return {
    device_ref_id: "1" as EntityId,
    kinds: [
      NotificationKind.HABITS_OF_THE_DAY,
      NotificationKind.STREAK_LAST_CALL,
    ],
    is_connected: true,
    ...overrides,
  };
}
