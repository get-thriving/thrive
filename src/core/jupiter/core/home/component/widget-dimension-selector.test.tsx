import {
  HomeTabTarget,
  WidgetDimension,
  WidgetType,
} from "@jupiter/webapi-client";
import { screen, within } from "@testing-library/react";
import type { ComponentProps } from "react";
import { describe, expect, it, vi } from "vitest";

import { WidgetDimensionSelector } from "#/core/home/component/widget-dimension-selector";
import { widgetConstraintsOf } from "#/core/home/testing/home-tab";
import { renderWithProviders } from "#/core/testing/render";

const CONSTRAINTS = widgetConstraintsOf({
  [WidgetType.MOTD]: {
    big: [WidgetDimension.DIM_1X1, WidgetDimension.DIM_2X2],
    small: [WidgetDimension.DIM_KX1],
  },
  [WidgetType.CALENDAR_DAY]: { big: [], small: [] },
});

function show(
  overrides: Partial<ComponentProps<typeof WidgetDimensionSelector>>,
) {
  return renderWithProviders(
    <WidgetDimensionSelector
      name="dimension"
      inputsEnabled
      target={HomeTabTarget.BIG_SCREEN}
      widgetType={WidgetType.MOTD}
      widgetConstraints={CONSTRAINTS}
      {...overrides}
    />,
  );
}

function value(): string {
  return document.querySelector<HTMLInputElement>("input[name='dimension']")!
    .value;
}

describe("WidgetDimensionSelector", () => {
  it("picks among the sizes the type comes in on the screen", async () => {
    const onChange = vi.fn();
    const { user } = show({ onChange });

    expect(value()).toBe(WidgetDimension.DIM_1X1);
    await user.click(screen.getByRole("combobox"));
    const options = within(screen.getByRole("listbox"));
    expect(
      options.getAllByRole("option").map((option) => option.textContent),
    ).toEqual(["1x1", "2x2"]);
    await user.click(options.getByRole("option", { name: "2x2" }));

    expect(value()).toBe(WidgetDimension.DIM_2X2);
    expect(onChange).toHaveBeenCalledWith(WidgetDimension.DIM_2X2);
  });

  it("starts from the first size the phone allows", () => {
    show({ target: HomeTabTarget.SMALL_SCREEN });

    expect(value()).toBe(WidgetDimension.DIM_KX1);
  });

  it("says so for a type it knows nothing of", () => {
    show({ widgetType: WidgetType.RANDOM_HABIT });

    expect(
      screen.getByText("No constraints for this widget type"),
    ).toBeTruthy();
  });

  it("changes nothing when inputs are off", () => {
    show({ inputsEnabled: false, defaultValue: WidgetDimension.DIM_2X2 });

    expect(value()).toBe(WidgetDimension.DIM_2X2);
    expect(screen.getByRole("combobox").getAttribute("aria-disabled")).toBe(
      "true",
    );
  });
});
