// A device for a test, as the WebAPI sends it (ADR 0027).
import type {
  ADate,
  Device,
  DeviceId,
  DeviceName,
  EntityId,
  Timestamp,
} from "@jupiter/webapi-client";
import { AppDistribution, AppPlatform, AppShell } from "@jupiter/webapi-client";

/** Chrome on a Windows computer, last used on the 5th of June. */
export function aDevice(overrides: Partial<Device> = {}): Device {
  return {
    ref_id: "1" as EntityId,
    version: 1,
    archived: false,
    created_time: "2026-01-02T09:00:00Z" as Timestamp,
    last_modified_time: "2026-01-02T09:00:00Z" as Timestamp,
    user_ref_id: "1",
    name: "Chrome on Windows" as DeviceName,
    has_chosen_name: false,
    device_id: "00000000-0000-0000-0000-000000000001" as DeviceId,
    app_shell: AppShell.BROWSER,
    app_platform: AppPlatform.DESKTOP_WINDOWS,
    app_distribution: AppDistribution.WEB,
    app_version: "1.2.3",
    last_seen_on: "2026-06-05" as ADate,
    ...overrides,
  };
}
