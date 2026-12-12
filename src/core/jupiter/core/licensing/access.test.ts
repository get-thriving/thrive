import { type Access, AccessState } from "@jupiter/webapi-client";
import { DateTime } from "luxon";
import { describe, expect, it } from "vitest";

import { LICENSE_PAGE, licenseBanner } from "#/core/licensing/access";

const NOW = DateTime.fromISO("2026-01-10T12:00:00Z");

function accessEnding(state: AccessState, days: number | null): Access {
  return {
    state,
    ends_at:
      days === null ? null : (NOW.plus({ days }).toISO() as string | null),
    seats: 5,
    licensee_name: null,
    license_ref_id: null,
  };
}

const INSTANCE_ADMIN = { onInstance: true, isAdmin: true };
const INSTANCE_USER = { onInstance: true, isAdmin: false };
const HOSTED = { onInstance: false, isAdmin: false };

describe("licenseBanner", () => {
  it("says nothing to a licensed user, or when there is no information", () => {
    expect(
      licenseBanner(accessEnding(AccessState.LICENSED, 100), NOW, HOSTED),
    ).toBeNull();
    expect(licenseBanner(undefined, NOW, HOSTED)).toBeNull();
    expect(licenseBanner(null, NOW, HOSTED)).toBeNull();
  });

  it("counts the days left of a trial", () => {
    const banner = licenseBanner(
      accessEnding(AccessState.TRIAL, 20),
      NOW,
      HOSTED,
    );

    expect(banner?.text).toBe("Your trial ends in 20 days.");
    expect(banner?.severity).toBe("info");
  });

  it("warns when the trial is about to end", () => {
    const banner = licenseBanner(
      accessEnding(AccessState.TRIAL, 3),
      NOW,
      HOSTED,
    );

    expect(banner?.severity).toBe("warning");
  });

  it("says today and one day properly", () => {
    expect(
      licenseBanner(accessEnding(AccessState.TRIAL, 1), NOW, HOSTED)?.text,
    ).toBe("Your trial ends in 1 day.");
    expect(
      licenseBanner(accessEnding(AccessState.TRIAL, -1), NOW, HOSTED)?.text,
    ).toBe("Your trial ends today.");
  });

  it("tells of the grace left after a license", () => {
    const banner = licenseBanner(
      accessEnding(AccessState.GRACE, 12),
      NOW,
      HOSTED,
    );

    expect(banner?.text).toBe(
      "Your license has run out. There are 12 days of grace left.",
    );
    expect(banner?.severity).toBe("warning");
  });

  it("says there is no license, and what that means", () => {
    const banner = licenseBanner(
      accessEnding(AccessState.READ_ONLY, null),
      NOW,
      HOSTED,
    );

    expect(banner?.text).toBe(
      "Your license has run out, so nothing can be added or changed. You can still look at everything, archive and remove things.",
    );
    expect(banner?.severity).toBe("error");
  });

  it("sends the admin of an instance to the license page", () => {
    const banner = licenseBanner(
      accessEnding(AccessState.GRACE, 5),
      NOW,
      INSTANCE_ADMIN,
    );

    expect(banner?.text).toMatch(/^This instance's license has run out\./);
    expect(banner?.manageLink).toBe(LICENSE_PAGE);
  });

  it("tells the others of an instance to ask their admin", () => {
    const banner = licenseBanner(
      accessEnding(AccessState.READ_ONLY, null),
      NOW,
      INSTANCE_USER,
    );

    expect(banner?.manageLink).toBeUndefined();
    expect(banner?.text).toBe(
      "This instance's license has run out, so nothing can be added or changed. You can still look at everything, archive and remove things. Ask an admin of this instance to renew it.",
    );
  });

  it("has no page to send a hosted user to yet", () => {
    const banner = licenseBanner(
      accessEnding(AccessState.TRIAL, 3),
      NOW,
      HOSTED,
    );

    expect(banner?.manageLink).toBeUndefined();
    expect(banner?.text).not.toMatch(/admin/);
  });
});
