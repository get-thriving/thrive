import {
  HomeTabTarget,
  WidgetDimension,
  WidgetType,
  WorkspaceFeature,
} from "@jupiter/webapi-client";
import { screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { WidgetTypeSelector } from "#/core/home/component/widget-type-selector";
import { widgetConstraintsOf } from "#/core/home/testing/home-tab";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

const CONSTRAINTS = widgetConstraintsOf({
  [WidgetType.MOTD]: {
    big: [WidgetDimension.DIM_1X1],
    small: [WidgetDimension.DIM_1X1],
  },
  [WidgetType.CALENDAR_DAY]: {
    big: [WidgetDimension.DIM_2X1],
    small: [],
  },
  [WidgetType.HABIT_INBOX_TASKS]: {
    big: [WidgetDimension.DIM_1X1],
    small: [WidgetDimension.DIM_1X1],
  },
});
CONSTRAINTS[WidgetType.HABIT_INBOX_TASKS].only_for_workspace_features = [
  WorkspaceFeature.HABITS,
];

function show(target: HomeTabTarget, onChange = vi.fn()) {
  const { user, workspace } = makeTopLevelInfo({
    workspace: aWorkspace([WorkspaceFeature.HABITS]),
  });
  return renderWithProviders(
    <WidgetTypeSelector
      user={user}
      workspace={workspace}
      name="type"
      inputsEnabled
      target={target}
      widgetConstraints={CONSTRAINTS}
      onChange={onChange}
    />,
  );
}

function value(): string {
  return document.querySelector<HTMLInputElement>("input[name='type']")!.value;
}

describe("WidgetTypeSelector", () => {
  it("offers the types that fit the screen, those of apps that are off greyed out", async () => {
    const onChange = vi.fn();
    const { user } = show(HomeTabTarget.BIG_SCREEN, onChange);

    expect(value()).toBe(WidgetType.MOTD);
    await user.click(screen.getByRole("combobox"));
    const options = within(screen.getByRole("listbox"));
    expect(
      options.getAllByRole("option").map((option) => option.textContent),
    ).toEqual(["Message of the Day", "Habit Tasks", "Calendar For Today"]);
    expect(
      options
        .getByRole("option", { name: "Habit Tasks" })
        .getAttribute("aria-disabled"),
    ).toBe("true");
    await user.click(
      options.getByRole("option", { name: "Calendar For Today" }),
    );

    expect(value()).toBe(WidgetType.CALENDAR_DAY);
    expect(onChange).toHaveBeenCalledWith(WidgetType.CALENDAR_DAY);
  });

  it("leaves out the types with no size for the phone", async () => {
    const { user } = show(HomeTabTarget.SMALL_SCREEN);

    await user.click(screen.getByRole("combobox"));

    expect(
      screen.queryByRole("option", { name: "Calendar For Today" }),
    ).toBeNull();
  });
});
