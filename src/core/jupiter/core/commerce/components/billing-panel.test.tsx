import type { Access } from "@jupiter/webapi-client";
import {
  AccessState,
  AppShell,
  SubscriptionStatus,
} from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import type { ReactNode } from "react";
import { useContext } from "react";
import { describe, expect, it } from "vitest";

import { BillingPanel } from "#/core/commerce/components/billing-panel";
import { aSubscription } from "#/core/commerce/testing/subscription";
import { FrontDoorInfoContext } from "#/core/infra/frontdoor-info-context";
import { anAccess } from "#/core/licensing/testing/access";
import { renderWithProviders } from "#/core/testing/render";

function InApp(props: { children: ReactNode }) {
  const defaults = useContext(FrontDoorInfoContext);
  return (
    <FrontDoorInfoContext.Provider
      value={{ ...defaults, appShell: AppShell.MOBILE_CAPACITOR }}
    >
      {props.children}
    </FrontDoorInfoContext.Provider>
  );
}

function show(
  access: Access | null,
  overrides: Partial<Parameters<typeof BillingPanel>[0]> = {},
  inApp = false,
) {
  const panel = (
    <BillingPanel
      inputsEnabled
      justSubscribed={false}
      checkoutCanceled={false}
      subscriptions={[]}
      {...overrides}
    />
  );
  return renderWithProviders(inApp ? <InApp>{panel}</InApp> : panel, {
    topLevelInfo: { access },
  });
}

function text(id: string): string {
  return document.getElementById(id)?.textContent ?? "";
}

describe("BillingPanel", () => {
  it("offers to subscribe during a trial, and says when it ends", async () => {
    show(anAccess(AccessState.TRIAL, "2026-07-01T12:00:00Z"));

    expect(
      await screen.findByText(/Your trial ends on July 1, 2026\./u),
    ).toBeTruthy();
    expect(text("billing-next-step")).toBe(
      "You are on a trial. Subscribe to keep going when it ends.",
    );
    const monthly = screen.getByRole("button", { name: "Subscribe monthly" });
    expect(monthly.getAttribute("value")).toBe("subscribe-monthly");
    expect(
      screen
        .getByRole("button", { name: "Subscribe yearly" })
        .getAttribute("value"),
    ).toBe("subscribe-yearly");
    expect(screen.queryByRole("button", { name: "Manage billing" })).toBeNull();
  });

  it("manages a subscription in force, and says how long it runs", async () => {
    show(anAccess(AccessState.LICENSED, "2026-07-15T12:00:00Z"), {
      subscriptions: [aSubscription(SubscriptionStatus.ACTIVE)],
    });

    expect(
      await screen.findByText(/It runs until July 15, 2026\./u),
    ).toBeTruthy();
    expect(
      screen
        .getByRole("button", { name: "Manage billing" })
        .getAttribute("value"),
    ).toBe("manage-billing");
    expect(
      screen.queryByRole("button", { name: "Subscribe monthly" }),
    ).toBeNull();
  });

  it("asks for a new way to pay when a payment failed", () => {
    show(anAccess(AccessState.GRACE), {
      subscriptions: [aSubscription(SubscriptionStatus.PAST_DUE)],
    });

    expect(
      screen
        .getByRole("button", { name: "Update payment method" })
        .getAttribute("value"),
    ).toBe("manage-billing");
  });

  it("thanks for a checkout that went through, and says nothing was charged for one left", () => {
    show(anAccess(AccessState.TRIAL), {
      justSubscribed: true,
      checkoutCanceled: true,
    });

    expect(text("billing-subscribed")).toMatch(/^Thank you!/u);
    expect(text("billing-canceled")).toBe("Nothing was charged.");
  });

  it("says when there is nothing to show", () => {
    show(null);

    expect(text("billing-state")).toBe(
      "There is no license information to show.",
    );
  });

  it("sells nothing in the store apps", () => {
    show(anAccess(AccessState.READ_ONLY), {}, true);

    expect(text("billing-next-step")).toBe(
      "There is no license, so nothing can be added or changed.",
    );
    expect(text("billing-not-in-app")).toBe(
      "Subscriptions can't be bought or changed in this app.",
    );
    expect(screen.queryByRole("button")).toBeNull();
  });

  it("can be turned off", () => {
    show(anAccess(AccessState.TRIAL), { inputsEnabled: false });

    expect(
      screen.getByRole("button", { name: "Subscribe monthly" }),
    ).toBeDisabled();
  });
});
