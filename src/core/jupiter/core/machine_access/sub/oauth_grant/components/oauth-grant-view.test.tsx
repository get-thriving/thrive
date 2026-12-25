import type { OAuthGrantSummary } from "@jupiter/webapi-client";
import { OAuthGrantStatus } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import {
  OAuthGrantView,
  oauthGrantStatusLabel,
} from "#/core/machine_access/sub/oauth_grant/components/oauth-grant-view";
import { renderWithProviders } from "#/core/testing/render";

function aGrant(overrides: Partial<OAuthGrantSummary> = {}): OAuthGrantSummary {
  return {
    ref_id: "1",
    client_id: "https://claude.example/client",
    redirect_uri: "https://claude.example/callback",
    status: OAuthGrantStatus.ACTIVE,
    created_time: "2026-06-01T12:00:00Z",
    refresh_issued_time: "2026-06-15T12:00:00Z",
    archived: false,
    ...overrides,
  } as OAuthGrantSummary;
}

describe("OAuthGrantView", () => {
  it("shows the app, its status and when it last refreshed its access", () => {
    renderWithProviders(<OAuthGrantView oauthGrant={aGrant()} />);

    expect(screen.getByText("https://claude.example/client")).toBeTruthy();
    expect(screen.getByText("Active")).toBeTruthy();
    expect(screen.getByText(/^Last active Jun 1[56], 2026/u)).toBeTruthy();
  });

  it("goes by when it was made, for an app that never refreshed", () => {
    renderWithProviders(
      <OAuthGrantView
        oauthGrant={aGrant({
          status: OAuthGrantStatus.PENDING,
          refresh_issued_time: null,
        })}
      />,
    );

    expect(screen.getByText("Waiting for the app")).toBeTruthy();
    expect(screen.getByText(/^Last active (Jun 1|May 31), 2026/u)).toBeTruthy();
  });
});

describe("oauthGrantStatusLabel", () => {
  it.each([
    [OAuthGrantStatus.EXPIRED, "Expired"],
    [OAuthGrantStatus.REVOKED, "Revoked"],
  ])("names %s", (status, label) => {
    expect(oauthGrantStatusLabel(status)).toBe(label);
  });
});
