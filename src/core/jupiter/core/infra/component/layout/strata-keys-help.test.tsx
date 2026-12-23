import { act, fireEvent, screen , render } from "@testing-library/react";
import { createMemoryRouter, RouterProvider } from "react-router";
import { describe, expect, it, vi } from "vitest";

import {
  type StrataColumnsApi,
  StrataColumnsContext,
} from "#/core/infra/component/layout/strata-columns-context";
import { StrataKeysHelp } from "#/core/infra/component/layout/strata-keys-help";
import { DEFAULT_KEY_BINDINGS } from "#/core/infra/strata/strata-key-defaults";
import { Providers } from "#/core/testing/render";

let bindings = DEFAULT_KEY_BINDINGS;
vi.mock("#/core/infra/component/use-strata-key-bindings", () => ({
  useStrataKeyBindings: () => bindings,
}));

function show(phone = false) {
  const router = createMemoryRouter(
    [
      {
        path: "*",
        Component: () => (
          <Providers>
            <StrataColumnsContext.Provider
              value={{ phone, slots: [] } as unknown as StrataColumnsApi}
            >
              <StrataKeysHelp />
              <input aria-label="Name" />
            </StrataColumnsContext.Provider>
          </Providers>
        ),
      },
    ],
    { initialEntries: ["/habits"] },
  );
  render(<RouterProvider router={router} />);
  return router;
}

function list(): HTMLElement | null {
  return screen.queryByRole("region", { name: "Keys that work now" });
}

describe("StrataKeysHelp", () => {
  it("opens on /, with the keys that always work, and closes on / or Escape", async () => {
    show();
    await screen.findByLabelText("Name");

    fireEvent.keyDown(window, { key: "/" });
    expect(list()).not.toBeNull();
    expect(
      list()!.querySelector("[data-strata-keys-help-key='search everything']"),
    ).not.toBeNull();

    // Other keys are held while it is open.
    fireEvent.keyDown(window, { key: "j" });
    expect(list()).not.toBeNull();

    fireEvent.keyDown(window, { key: "/" });
    expect(list()).toBeNull();

    fireEvent.keyDown(window, { key: "/" });
    fireEvent.keyDown(window, { key: "Escape" });
    expect(list()).toBeNull();
  });

  it("closes for a shortcut, a click around it, leaving the window, or another page", async () => {
    const router = show();
    await screen.findByLabelText("Name");

    fireEvent.keyDown(window, { key: "/" });
    fireEvent.keyDown(window, { key: "k", metaKey: true });
    expect(list()).toBeNull();

    fireEvent.keyDown(window, { key: "/" });
    fireEvent.click(list()!);
    expect(list()).toBeNull();

    fireEvent.keyDown(window, { key: "/" });
    fireEvent.blur(window);
    expect(list()).toBeNull();

    fireEvent.keyDown(window, { key: "/" });
    await act(async () => {
      await router.navigate("/chores");
    });
    expect(list()).toBeNull();
  });

  it("does not open on a phone", async () => {
    show(true);
    fireEvent.keyDown(window, { key: "/" });
    expect(list()).toBeNull();
  });

  it("leaves / to a field being typed in", async () => {
    show();
    fireEvent.keyDown(await screen.findByLabelText("Name"), { key: "/" });
    expect(list()).toBeNull();
  });

  it("leaves / to an action the user gave it to", async () => {
    bindings = { ...DEFAULT_KEY_BINDINGS };
    const action = Object.keys(bindings)[0] as keyof typeof bindings;
    bindings[action] = "/";
    try {
      show();
      await screen.findByLabelText("Name");
      fireEvent.keyDown(window, { key: "/" });
      expect(list()).toBeNull();
    } finally {
      bindings = DEFAULT_KEY_BINDINGS;
    }
  });
});
