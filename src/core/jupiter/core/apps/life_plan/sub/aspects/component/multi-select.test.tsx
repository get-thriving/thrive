import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { AspectMultiSelect } from "#/core/apps/life_plan/sub/aspects/component/multi-select";
import { anAspect } from "#/core/apps/life_plan/testing/life-plan";
import { renderWithProviders } from "#/core/testing/render";

const ASPECTS = [
  anAspect("1", "Life", null, ["2", "3"]),
  anAspect("2", "Health", "1"),
  anAspect("3", "Work", "1"),
];

function value(): string {
  return document.querySelector<HTMLInputElement>("input[name='aspects']")!
    .value;
}

describe("AspectMultiSelect", () => {
  it("picks many aspects, no more than allowed", async () => {
    const onChange = vi.fn();
    const { user } = renderWithProviders(
      <AspectMultiSelect
        name="aspects"
        label="Aspects"
        inputsEnabled
        disabled={false}
        allAspects={ASPECTS}
        defaultValue={["2"]}
        maxSelections={2}
        onChange={onChange}
      />,
    );

    expect(value()).toBe("2");
    expect(await screen.findByText("Select up to 2.")).toBeTruthy();
    await user.click(screen.getByRole("combobox", { name: "Aspects" }));
    expect(
      screen.getAllByRole("option").map((option) => option.textContent),
    ).toEqual([" Life", "- Health", "- Work"]);
    await user.click(screen.getByRole("option", { name: "- Work" }));
    expect(value()).toBe("2,3");
    expect(onChange).toHaveBeenLastCalledWith(["2", "3"]);
    expect(screen.getByRole("option", { name: "Life" })).toHaveAttribute(
      "aria-disabled",
      "true",
    );
  });

  it("follows the aspects it is given, leaving out ones it does not know", async () => {
    renderWithProviders(
      <AspectMultiSelect
        name="aspects"
        label="Aspects"
        inputsEnabled={false}
        disabled
        allAspects={ASPECTS}
        value={["3", "99"]}
      />,
    );

    expect(
      await screen.findByRole("combobox", { name: "Aspects" }),
    ).toBeDisabled();
    expect(value()).toBe("3");
  });
});
