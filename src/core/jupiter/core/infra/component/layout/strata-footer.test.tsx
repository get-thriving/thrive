import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import {
  type StrataColumnsApi,
  StrataColumnsContext,
} from "#/core/infra/component/layout/strata-columns-context";
import { StrataFooter } from "#/core/infra/component/layout/strata-footer";
import { DEFAULT_KEY_BINDINGS } from "#/core/infra/strata/strata-key-defaults";
import type { StrataPlacedSlot } from "#/core/infra/strata/strata-layout-for";
import { renderWithProviders } from "#/core/testing/render";

vi.mock("#/core/infra/component/use-strata-key-bindings", () => ({
  useStrataKeyBindings: () => DEFAULT_KEY_BINDINGS,
}));

function show(columns: Partial<StrataColumnsApi> | null) {
  return renderWithProviders(
    <StrataColumnsContext.Provider value={columns as StrataColumnsApi | null}>
      <StrataFooter />
      <p>page</p>
    </StrataColumnsContext.Provider>,
  );
}

describe("StrataFooter", () => {
  it("lists the keys that work now", async () => {
    show({
      phone: false,
      slots: [
        { key: "habits", subject: 0, focused: false, state: "open" },
      ] as unknown as StrataPlacedSlot[],
    });

    const footer = await screen.findByRole("contentinfo", {
      name: "Keys that work now",
    });
    expect(
      footer.querySelectorAll("[data-strata-footer-key]").length,
    ).toBeGreaterThan(0);
    expect(footer.querySelector("kbd")).not.toBeNull();
  });

  it("is not on a phone, nor without columns", async () => {
    show({ phone: true, slots: [] });
    await screen.findByText("page");
    expect(document.getElementById("strata-footer")).toBeNull();
  });

  it("is not where there are no columns at all", async () => {
    show(null);
    await screen.findByText("page");
    expect(document.getElementById("strata-footer")).toBeNull();
  });
});
