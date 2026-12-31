import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { StrataSplitColumn } from "#/core/infra/component/layout/strata-split-column";
import type { StrataPlacedSlot } from "#/core/infra/strata/strata-layout-for";
import { renderWithProviders } from "#/core/testing/render";

const COLUMN = {
  key: "split:notes",
  kind: "split",
  state: "open",
  left: 400,
  width: 300,
  units: 2,
  focused: true,
  alone: false,
  fullScreen: false,
  subject: 0,
} as unknown as StrataPlacedSlot;

describe("StrataSplitColumn", () => {
  it("is a column for a section, with a host for its body, which folds back", async () => {
    const setHost = vi.fn();
    const onFold = vi.fn();
    const { user } = renderWithProviders(
      <StrataSplitColumn
        id="notes"
        title="Notes"
        view={false}
        column={COLUMN}
        offsetLeft={0}
        animate={false}
        onFocus={() => {}}
        onFold={onFold}
        setHost={setHost}
      />,
    );

    await user.click(
      await screen.findByRole("button", {
        name: "Fold Notes back into its section",
      }),
    );
    expect(onFold).toHaveBeenCalledOnce();
    const host = setHost.mock.calls.find(([, el]) => el !== null)!;
    expect(host[0]).toBe("notes");
    expect(
      (host[1] as HTMLElement).hasAttribute("data-strata-split-host"),
    ).toBe(true);
    expect(document.getElementById("split-panel-notes")).not.toBeNull();
  });

  it("closes a view of a panel", async () => {
    renderWithProviders(
      <StrataSplitColumn
        id="history"
        title="History"
        view
        column={COLUMN}
        offsetLeft={0}
        animate={false}
        onFocus={() => {}}
        onFold={() => {}}
        setHost={() => {}}
      />,
    );

    expect(
      await screen.findByRole("button", { name: "Close History" }),
    ).toBeTruthy();
  });
});
