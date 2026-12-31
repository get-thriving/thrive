import { JournalSource } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { JournalSourceTag } from "#/core/apps/journals/component/tag";
import { renderWithProviders } from "#/core/testing/render";

describe("JournalSourceTag", () => {
  it.each([
    [JournalSource.USER, "User", "MuiChip-colorInfo"],
    [JournalSource.GENERATED, "Generated", "MuiChip-colorWarning"],
  ])("says a journal from %s is so", async (source, label, color) => {
    renderWithProviders(<JournalSourceTag source={source} />);

    const chip = (await screen.findByText(label)).closest(".MuiChip-root")!;
    expect(chip.className).toContain(color);
  });
});
