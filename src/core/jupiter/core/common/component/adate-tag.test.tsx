import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { ADate } from "@jupiter/webapi-client";

import { ADateTag } from "#/core/common/component/adate-tag";
import { renderWithProviders } from "#/core/testing/render";

describe("ADateTag", () => {
  it("says the date with what it is, day first", async () => {
    renderWithProviders(
      <ADateTag label="Due" date={"2026-03-04" as ADate} outlined />,
    );

    const chip = (await screen.findByText("Due 04/03/2026")).closest(
      ".MuiChip-root",
    )!;
    expect(chip.className).toContain("MuiChip-outlined");
    expect(chip.className).toContain("MuiChip-colorInfo");
  });
});
