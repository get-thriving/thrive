import { screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { InlineRowField } from "#/core/infra/component/inline-row";
import type {
  InlineRow,
  InlineRowState,
} from "#/core/infra/component/use-inline-row";
import { renderWithProviders } from "#/core/testing/render";

function aRow(
  state: InlineRowState,
  overrides: Partial<InlineRow<string>> = {},
): InlineRow<string> {
  return {
    value: "one",
    state,
    message: null,
    edit: vi.fn(),
    commit: vi.fn(),
    canUndo: false,
    undo: vi.fn(),
    retry: vi.fn(),
    revert: vi.fn(),
    savedCount: 0,
    ...overrides,
  };
}

function show(row: InlineRow<string>) {
  return renderWithProviders(
    <InlineRowField
      id="word"
      label="Word"
      row={row}
      extra={<button type="button">Extra</button>}
    >
      <input aria-label="The word" />
    </InlineRowField>,
  );
}

function group(): HTMLElement {
  return screen.getByRole("group", { name: "Word" });
}

describe("InlineRowField", () => {
  it("is a group named by its label, saying its state, with its controls", async () => {
    show(aRow("idle"));

    await screen.findByRole("group", { name: "Word" });
    expect(group().dataset.inlineRow).toBe("word");
    expect(group().dataset.inlineState).toBe("idle");
    expect(group().dataset.inlineSavedCount).toBe("0");
    expect(within(group()).getByLabelText("The word")).toBeTruthy();
    expect(within(group()).getByRole("button", { name: "Extra" })).toBeTruthy();
    expect(within(group()).queryByRole("alert")).toBeNull();
  });

  it("says it is saving", async () => {
    show(aRow("saving"));

    expect(await screen.findByText("Saving…")).toBeTruthy();
  });

  it("says it is saved, and offers to undo", async () => {
    const row = aRow("saved", { canUndo: true });
    const { user } = show(row);

    expect(await screen.findByText("✓ Saved")).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "↺ Undo" }));
    expect(row.undo).toHaveBeenCalled();
  });

  it("offers no undo when there is nothing to put back", async () => {
    show(aRow("idle"));

    await screen.findByRole("group", { name: "Word" });
    expect(screen.queryByRole("button", { name: "↺ Undo" })).toBeNull();
  });

  it("says why a change is held, and puts the saved value back", async () => {
    const row = aRow("held", { message: "Say something" });
    const { user } = show(row);

    expect((await screen.findByRole("alert")).textContent).toBe(
      "Not saved: Say something",
    );
    await user.click(screen.getByRole("button", { name: "Put back" }));
    expect(row.revert).toHaveBeenCalled();
  });

  it("says what was refused, and retries or puts back", async () => {
    const row = aRow("failed", { message: "No" });
    const { user } = show(row);

    expect((await screen.findByRole("alert")).textContent).toBe(
      "Not saved. No",
    );
    await user.click(screen.getByRole("button", { name: "Retry" }));
    await user.click(screen.getByRole("button", { name: "Put back" }));
    expect(row.retry).toHaveBeenCalled();
    expect(row.revert).toHaveBeenCalled();
  });
});

describe("InlineRowField, compact", () => {
  function showCompact(row: InlineRow<string>) {
    return renderWithProviders(
      <InlineRowField id="key" label="Key" row={row} compact>
        <button type="button">Toggle</button>
      </InlineRowField>,
    );
  }

  it("is only its control, named by its label, saying its state", async () => {
    showCompact(aRow("saved", { canUndo: true, savedCount: 1 }));

    const theGroup = await screen.findByRole("group", { name: "Key" });
    expect(theGroup.dataset.inlineRow).toBe("key");
    expect(theGroup.dataset.inlineState).toBe("saved");
    expect(theGroup.dataset.inlineSavedCount).toBe("1");
    expect(screen.queryByText("Key")).toBeNull();
    expect(screen.queryByText("✓ Saved")).toBeNull();
    expect(screen.queryByRole("button", { name: "↺ Undo" })).toBeNull();
  });

  it("still says when a change was not saved", async () => {
    showCompact(aRow("failed", { message: "Try again" }));

    expect((await screen.findByRole("alert")).textContent).toBe(
      "Not saved. Try again",
    );
  });
});
