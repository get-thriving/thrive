// How the app looks for a user, for a test, as the WebAPI sends it (ADR 0027).
import type {
  EntityId,
  Timestamp,
  WebUiSettings,
} from "@jupiter/webapi-client";
import { ColorScheme } from "@jupiter/webapi-client";

/** The device's colours, the rail shut, and the standard key bindings. */
export function aWebUiSettings(
  overrides: Partial<WebUiSettings> = {},
): WebUiSettings {
  return {
    ref_id: "1" as EntityId,
    version: 1,
    archived: false,
    created_time: "2026-06-01T09:00:00Z" as Timestamp,
    last_modified_time: "2026-06-01T09:00:00Z" as Timestamp,
    user_ref_id: "1",
    color_scheme: ColorScheme.SYSTEM,
    use_expanded_rail: false,
    key_bindings: {},
    ...overrides,
  };
}
