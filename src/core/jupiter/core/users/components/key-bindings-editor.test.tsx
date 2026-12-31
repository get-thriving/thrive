import { KeyboardAction } from "@jupiter/webapi-client";
import { act, screen, waitFor } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { aGlobalError } from "#/core/infra/action-result";
import { DEFAULT_KEY_BINDINGS } from "#/core/infra/strata/strata-key-defaults";
import { renderWithProviders } from "#/core/testing/render";
import { KeyBindingsEditor } from "#/core/users/components/key-bindings-editor";

function show(
  bindings = DEFAULT_KEY_BINDINGS,
  answer: unknown = { ok: true },
  inputsEnabled = true,
) {
  const posted: Array<Record<string, string>> = [];
  const result = renderWithProviders(
    <KeyBindingsEditor bindings={bindings} inputsEnabled={inputsEnabled} />,
    {
      path: "/app/workspace/account",
      action: async ({ request }) => {
        posted.push(
          Object.fromEntries((await request.formData()).entries()) as Record<
            string,
            string
          >,
        );
        return answer;
      },
    },
  );
  return { ...result, posted };
}

function keyOf(action: KeyboardAction): HTMLButtonElement {
  return document.getElementById(`key-binding-${action}`) as HTMLButtonElement;
}

describe("KeyBindingsEditor", () => {
  it("waits for a key for the action clicked, and saves all the keys with it", async () => {
    const { user, posted } = show();

    await user.click(keyOf(KeyboardAction.COLUMN_PREVIOUS));
    expect(keyOf(KeyboardAction.COLUMN_PREVIOUS).textContent).toBe(
      "press a key…",
    );
    expect(
      keyOf(KeyboardAction.COLUMN_PREVIOUS).getAttribute("aria-pressed"),
    ).toBe("true");
    await user.keyboard("g");

    await screen.findAllByText("h");
    expect(posted.length).toBe(1);
    expect(posted[0].intent).toBe("set-key-bindings");
    expect(JSON.parse(posted[0].keyBindings)).toEqual({
      ...DEFAULT_KEY_BINDINGS,
      [KeyboardAction.COLUMN_PREVIOUS]: "g",
    });
  });

  it("refuses a key another action has, and waits for another", async () => {
    const { user, posted } = show();

    await user.click(keyOf(KeyboardAction.COLUMN_PREVIOUS));
    await user.keyboard("l");

    expect(
      document.getElementById("key-bindings-warning")!.textContent,
    ).toMatch(/is already the key to “Column to the right”/u);
    expect(keyOf(KeyboardAction.COLUMN_PREVIOUS).textContent).toBe(
      "press a key…",
    );
    expect(posted).toEqual([]);
  });

  it("leaves the key as it was on Escape, or on the same key", async () => {
    const { user, posted } = show();

    await user.click(keyOf(KeyboardAction.COLUMN_PREVIOUS));
    await user.keyboard("{Escape}");
    expect(keyOf(KeyboardAction.COLUMN_PREVIOUS).textContent).toBe("h");

    await user.click(keyOf(KeyboardAction.COLUMN_PREVIOUS));
    await user.keyboard("h");
    expect(keyOf(KeyboardAction.COLUMN_PREVIOUS).textContent).toBe("h");
    expect(posted).toEqual([]);
  });

  it("puts one key back to its default, or all of them", async () => {
    const { user, posted } = show({
      ...DEFAULT_KEY_BINDINGS,
      [KeyboardAction.COLUMN_PREVIOUS]: "g",
    });

    expect(keyOf(KeyboardAction.COLUMN_PREVIOUS).textContent).toBe("g");
    await user.click(
      document.getElementById(
        `key-binding-${KeyboardAction.COLUMN_PREVIOUS}-reset`,
      )!,
    );
    // Each reset is sent, and the buttons wait for it, as a person would.
    const resetAll = screen.getByRole("button", { name: "Reset to defaults" });
    await waitFor(() => expect(resetAll).toBeEnabled());
    await user.click(resetAll);

    await act(async () => {});
    expect(posted).toEqual([
      { intent: "reset-key-binding", action: KeyboardAction.COLUMN_PREVIOUS },
      { intent: "reset-key-bindings" },
    ]);
  });

  it("has nothing to reset when every key is its default", () => {
    show();

    expect(
      screen.getByRole("button", { name: "Reset to defaults" }),
    ).toBeDisabled();
    expect(
      document.getElementById(
        `key-binding-${KeyboardAction.COLUMN_PREVIOUS}-reset`,
      ),
    ).toBeNull();
  });

  it("shows why the keys could not be saved", async () => {
    const { user } = show(DEFAULT_KEY_BINDINGS, aGlobalError("Could not save"));

    await user.click(keyOf(KeyboardAction.COLUMN_PREVIOUS));
    await user.keyboard("g");

    expect(await screen.findByText("Could not save")).toBeTruthy();
  });

  it("changes nothing when inputs are off", () => {
    show(DEFAULT_KEY_BINDINGS, {}, false);

    expect(keyOf(KeyboardAction.COLUMN_PREVIOUS)).toBeDisabled();
  });
});
