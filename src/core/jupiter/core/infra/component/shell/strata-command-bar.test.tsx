import { fireEvent, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { StrataCommandBar } from "#/core/infra/component/shell/strata-command-bar";
import { renderWithProviders } from "#/core/testing/render";

describe("StrataCommandBar", () => {
  it("opens the search on a click, and on Cmd-K or Ctrl-K", async () => {
    const onOpen = vi.fn();
    const { user, unmount } = renderWithProviders(
      <StrataCommandBar onOpen={onOpen} />,
    );

    await user.click(await screen.findByRole("button", { name: "Search" }));
    fireEvent.keyDown(window, { key: "k", metaKey: true });
    fireEvent.keyDown(window, { key: "K", ctrlKey: true });
    fireEvent.keyDown(window, { key: "k" });
    expect(onOpen).toHaveBeenCalledTimes(3);

    unmount();
    fireEvent.keyDown(window, { key: "k", metaKey: true });
    expect(onOpen).toHaveBeenCalledTimes(3);
  });
});
