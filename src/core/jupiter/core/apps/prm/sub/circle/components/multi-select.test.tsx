import type { EntityId } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { CircleMultiSelect } from "#/core/apps/prm/sub/circle/components/multi-select";
import { aCircle } from "#/core/apps/prm/testing/prm";
import { renderWithProviders } from "#/core/testing/render";

const CIRCLES = [
  aCircle("1", "Work"),
  aCircle("2", "family"),
  aCircle("3", "Climbing 10"),
  aCircle("4", "Climbing 9"),
];

function value(): string {
  return document.querySelector<HTMLInputElement>("input[name='circles']")!
    .value;
}

describe("CircleMultiSelect", () => {
  it("lists the circles in natural order, and picks many", async () => {
    const onChange = vi.fn();
    const { user } = renderWithProviders(
      <CircleMultiSelect
        name="circles"
        label="Circles"
        inputsEnabled
        disabled={false}
        allCircles={CIRCLES}
        defaultValue={["1" as EntityId]}
        onChange={onChange}
      />,
    );

    expect(value()).toBe("1");
    await user.click(await screen.findByRole("combobox", { name: "Circles" }));
    expect(
      screen.getAllByRole("option").map((option) => option.textContent),
    ).toEqual(["Climbing 9", "Climbing 10", "family", "Work"]);
    await user.click(screen.getByRole("option", { name: "family" }));
    expect(value()).toBe("1,2");
    expect(onChange).toHaveBeenLastCalledWith(["1", "2"]);
  });

  it("picks no more than the most allowed", async () => {
    const { user } = renderWithProviders(
      <CircleMultiSelect
        name="circles"
        label="Circles"
        inputsEnabled
        disabled={false}
        allCircles={CIRCLES}
        defaultValue={["1" as EntityId, "2" as EntityId]}
        maxSelections={2}
      />,
    );

    expect(await screen.findByText("Select up to 2.")).toBeTruthy();
    await user.click(screen.getByRole("combobox", { name: "Circles" }));
    expect(screen.getByRole("option", { name: "Climbing 9" })).toHaveAttribute(
      "aria-disabled",
      "true",
    );
    // One picked can still be taken out, which makes room for another.
    await user.click(screen.getByRole("option", { name: "Work" }));
    expect(value()).toBe("2");
    await user.click(screen.getByRole("option", { name: "Climbing 9" }));
    expect(value()).toBe("2,4");
  });

  it("follows the circles it is given, and leaves out ones it does not know", async () => {
    renderWithProviders(
      <CircleMultiSelect
        name="circles"
        label="Circles"
        inputsEnabled
        disabled={false}
        allCircles={CIRCLES}
        value={["3" as EntityId, "99" as EntityId]}
      />,
    );

    expect(await screen.findByText("Climbing 10")).toBeTruthy();
    expect(value()).toBe("3");
  });

  it("is off when there are no circles to pick", async () => {
    renderWithProviders(
      <CircleMultiSelect
        name="circles"
        label="Circles"
        inputsEnabled
        disabled={false}
        allCircles={[]}
      />,
    );

    expect(
      await screen.findByRole("combobox", { name: "Circles" }),
    ).toBeDisabled();
  });
});
