import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { AspectSelect } from "#/core/apps/life_plan/sub/aspects/component/select";
import { anAspect } from "#/core/apps/life_plan/testing/life-plan";
import { renderWithProviders } from "#/core/testing/render";

// Life > Health, Work > Career.
const ASPECTS = [
  anAspect("1", "Life", null, ["2", "3"]),
  anAspect("2", "Health", "1"),
  anAspect("3", "Work", "1", ["4"]),
  anAspect("4", "Career", "3"),
];

function value(): string {
  return document.querySelector<HTMLInputElement>("input[name='aspect']")!
    .value;
}

describe("AspectSelect", () => {
  it("lists the aspects as a tree, starting at the root", async () => {
    const { user } = renderWithProviders(
      <AspectSelect
        name="aspect"
        label="Aspect"
        inputsEnabled
        disabled={false}
        allAspects={ASPECTS}
      />,
    );

    const field = await screen.findByRole("combobox", { name: "Aspect" });
    expect(field).toHaveValue("Life");
    expect(value()).toBe("1");
    await user.click(field);
    expect(
      screen.getAllByRole("option").map((option) => option.textContent),
    ).toEqual([" Life", "- Health", "- Work", "-- Career"]);
  });

  it("sends the aspect picked, over the one it started with", async () => {
    const onChange = vi.fn();
    const { user } = renderWithProviders(
      <AspectSelect
        name="aspect"
        label="Aspect"
        inputsEnabled
        disabled={false}
        allAspects={ASPECTS}
        defaultValue="2"
        onChange={onChange}
      />,
    );

    const field = await screen.findByRole("combobox", { name: "Aspect" });
    expect(field).toHaveValue("Health");
    await user.click(field);
    await user.click(screen.getByRole("option", { name: "-- Career" }));
    expect(field).toHaveValue("Career");
    expect(value()).toBe("4");
    expect(onChange).toHaveBeenCalledWith("4");
  });

  it("follows the aspect it is given", async () => {
    renderWithProviders(
      <AspectSelect
        name="aspect"
        label="Aspect"
        inputsEnabled={false}
        disabled
        allAspects={ASPECTS}
        value="3"
      />,
    );

    const field = await screen.findByRole("combobox", { name: "Aspect" });
    expect(field).toHaveValue("Work");
    expect(field).toBeDisabled();
    expect(value()).toBe("3");
  });

  it("keeps an aspect it does not know, with no name", async () => {
    renderWithProviders(
      <AspectSelect
        name="aspect"
        label="Aspect"
        inputsEnabled
        disabled={false}
        allAspects={ASPECTS}
        defaultValue="99"
      />,
    );

    expect(await screen.findByRole("combobox", { name: "Aspect" })).toHaveValue(
      "",
    );
    expect(value()).toBe("99");
  });
});
