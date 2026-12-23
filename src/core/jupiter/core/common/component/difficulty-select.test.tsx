import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { Difficulty } from "@jupiter/webapi-client";

import { DifficultySelect } from "#/core/common/component/difficulty-select";
import { renderWithProviders } from "#/core/testing/render";

function sent(): string {
  return document.querySelector<HTMLInputElement>("input[name='difficulty']")!
    .value;
}

describe("DifficultySelect", () => {
  it("sends the difficulty picked, and says so", async () => {
    const onChange = vi.fn();
    const { user } = renderWithProviders(
      <DifficultySelect
        name="difficulty"
        defaultValue={Difficulty.EASY}
        inputsEnabled
        onChange={onChange}
      />,
    );

    expect(sent()).toBe(Difficulty.EASY);
    await user.click(await screen.findByRole("button", { name: "Hard" }));
    expect(sent()).toBe(Difficulty.HARD);
    expect(onChange).toHaveBeenCalledWith(Difficulty.HARD);

    // Picking it again does not leave it without one.
    await user.click(screen.getByRole("button", { name: "Hard" }));
    expect(sent()).toBe(Difficulty.HARD);
  });
});
