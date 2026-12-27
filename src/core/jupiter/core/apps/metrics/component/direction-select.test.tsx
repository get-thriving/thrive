import { MetricDirection } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { MetricDirectionSelect } from "#/core/apps/metrics/component/direction-select";
import { renderWithProviders } from "#/core/testing/render";

function value(): string {
  return document.querySelector<HTMLInputElement>("input[name='direction']")!
    .value;
}

describe("MetricDirectionSelect", () => {
  it("picks which way is good, and keeps it when picked again", async () => {
    const { user } = renderWithProviders(
      <MetricDirectionSelect
        name="direction"
        defaultValue={MetricDirection.NONE}
        inputsEnabled
      />,
    );

    expect(await screen.findByRole("button", { name: "None" })).toHaveAttribute(
      "aria-pressed",
      "true",
    );
    await user.click(screen.getByRole("button", { name: "Down Is Good" }));
    expect(value()).toBe(MetricDirection.DOWN_IS_GOOD);
    await user.click(screen.getByRole("button", { name: "Down Is Good" }));
    expect(value()).toBe(MetricDirection.DOWN_IS_GOOD);
    await user.click(screen.getByRole("button", { name: "Up Is Good" }));
    expect(value()).toBe(MetricDirection.UP_IS_GOOD);
  });

  it("is locked when inputs are off", async () => {
    renderWithProviders(
      <MetricDirectionSelect
        name="direction"
        defaultValue={MetricDirection.UP_IS_GOOD}
        inputsEnabled={false}
      />,
    );

    expect(await screen.findByRole("button", { name: "None" })).toBeDisabled();
    expect(value()).toBe(MetricDirection.UP_IS_GOOD);
  });

  it("tells of each change", async () => {
    const changes: MetricDirection[] = [];
    const { user } = renderWithProviders(
      <MetricDirectionSelect
        name="direction"
        defaultValue={MetricDirection.NONE}
        inputsEnabled
        onChange={(direction) => changes.push(direction)}
      />,
    );

    await user.click(await screen.findByRole("button", { name: "Up Is Good" }));
    await user.click(screen.getByRole("button", { name: "Up Is Good" }));

    expect(changes).toEqual([MetricDirection.UP_IS_GOOD]);
  });
});
