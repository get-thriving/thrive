import type { Access } from "@jupiter/webapi-client";
import { AccessState, Hosting, UserRole } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import type { ReactNode } from "react";
import { useContext } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { GlobalPropertiesContext } from "#/core/config-client";
import { LicenseBanner } from "#/core/licensing/components/license-banner";
import { anAccess } from "#/core/licensing/testing/access";
import { renderWithProviders } from "#/core/testing/render";
import { aUser } from "#/core/users/testing/user";

function Hosted(props: { hosting: Hosting; children: ReactNode }) {
  const defaults = useContext(GlobalPropertiesContext);
  return (
    <GlobalPropertiesContext.Provider
      value={{ ...defaults, hosting: props.hosting }}
    >
      {props.children}
    </GlobalPropertiesContext.Provider>
  );
}

function show(
  access: Access | null,
  hosting = Hosting.HOSTED_GLOBAL,
  role = UserRole.STANDARD,
) {
  return renderWithProviders(
    <Hosted hosting={hosting}>
      <LicenseBanner />
    </Hosted>,
    { topLevelInfo: { access, user: aUser({ role }) } },
  );
}

describe("LicenseBanner", () => {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(new Date("2026-06-15T12:00:00Z"));
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("counts down the user's trial, and can be dismissed", async () => {
    const { user } = show(anAccess(AccessState.TRIAL, "2026-06-18T12:00:00Z"));

    const banner = await screen.findByRole("alert");
    expect(banner.textContent).toContain("Your trial ends in 3 days.");
    expect(screen.queryByRole("link", { name: "License" })).toBeNull();

    await user.click(screen.getByRole("button", { name: "Close" }));
    expect(screen.queryByRole("alert")).toBeNull();
  });

  it("says nothing of a license in force", () => {
    show(anAccess(AccessState.LICENSED));

    expect(screen.queryByRole("alert")).toBeNull();
  });

  it("sends an instance's admin to its license page", async () => {
    show(anAccess(AccessState.READ_ONLY), Hosting.SELF_HOSTED, UserRole.ADMIN);

    expect((await screen.findByRole("alert")).textContent).toContain(
      "This instance's license has run out",
    );
    expect(
      screen.getByRole("link", { name: "License" }).getAttribute("href"),
    ).toBe("/app/workspace/admin/license");
  });

  it("tells the rest of an instance's users to ask an admin", async () => {
    show(anAccess(AccessState.GRACE), Hosting.SELF_HOSTED);

    expect((await screen.findByRole("alert")).textContent).toContain(
      "Ask an admin of this instance to renew it.",
    );
    expect(screen.queryByRole("link", { name: "License" })).toBeNull();
  });
});
