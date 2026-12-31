// The nudges of a user for a test, as the WebAPI sends them (ADR 0027).
import type {
  DeviceNotifications,
  EntityId,
  NotificationSettings,
  Timestamp,
} from "@jupiter/webapi-client";

/** What a user starts with. */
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
    wants_habits_of_the_day: true,
    wants_streak_last_call: true,
    habits_of_the_day_time: "19:00",
    streak_last_call_time: "21:30",
    ...overrides,
  };
}

/** Device 1, which is on. */
export function aNotifiedDevice(
  overrides: Partial<DeviceNotifications> = {},
): DeviceNotifications {
  return {
    device_ref_id: "1" as EntityId,
    is_on: true,
    is_connected: true,
    ...overrides,
  };
}
