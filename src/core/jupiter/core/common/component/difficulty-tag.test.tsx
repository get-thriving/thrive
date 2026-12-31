import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { Difficulty } from "@jupiter/webapi-client";

import { DifficultyTag } from "#/core/common/component/difficulty-tag";
import { renderWithProviders } from "#/core/testing/render";

describe("DifficultyTag", () => {
  it("names the value, in a colour of its own", async () => {
    renderWithProviders(
      <>
        <DifficultyTag difficulty={Difficulty.EASY} />
        <DifficultyTag difficulty={Difficulty.HARD} />
      </>,
    );

    expect(
      (await screen.findByText("Easy")).closest(".MuiChip-root")!.className,
    ).toContain("MuiChip-colorDefault");
    expect(
      (await screen.findByText("Hard")).closest(".MuiChip-root")!.className,
    ).toContain("MuiChip-colorError");
  });
});
