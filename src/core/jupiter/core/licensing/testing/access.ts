// Where a user stands with their license, as the WebUI gets it (ADR 0027).
import type { Access, Timestamp } from "@jupiter/webapi-client";
import { AccessState } from "@jupiter/webapi-client";

/** Access in a state, for one seat, running until `endsAt` if given. */
export function anAccess(
  state: AccessState = AccessState.LICENSED,
  endsAt: string | null = null,
  overrides: Partial<Access> = {},
): Access {
  return {
    state,
    ends_at: endsAt as Timestamp | null,
    seats: 1,
    licensee_name: null,
    license_ref_id: null,
    ...overrides,
  };
}
