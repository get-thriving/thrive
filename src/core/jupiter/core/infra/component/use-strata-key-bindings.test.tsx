import { KeyboardAction } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { useStrataKeyBindings } from "#/core/infra/component/use-strata-key-bindings";
import { renderWithProviders } from "#/core/testing/render";

function Shows() {
  const bindings = useStrataKeyBindings();
  return (
    <p>
      {bindings[KeyboardAction.NEXT]} {bindings[KeyboardAction.PREVIOUS]}
    </p>
  );
}

describe("useStrataKeyBindings", () => {
  it("is the keys the user chose, the defaults for the rest", async () => {
    renderWithProviders(<Shows />, {
      rootData: { keyBindings: { [KeyboardAction.NEXT]: "Shift+n" } },
    });

    expect(await screen.findByText("Shift+n k")).toBeTruthy();
  });

  it("is the defaults without root data", async () => {
    renderWithProviders(<Shows />);

    expect(await screen.findByText("j k")).toBeTruthy();
  });
});
