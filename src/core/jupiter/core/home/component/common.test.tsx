import type { ADate } from "@jupiter/webapi-client";
import {
  UserFeature,
  WidgetDimension,
  WidgetType,
  WorkspaceFeature,
} from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import {
  WidgetContainer,
  WidgetFeatureNotAvailableBanner,
  getDeterministicRandomElement,
} from "#/core/home/component/common";
import { renderWithProviders } from "#/core/testing/render";

function container(dimension: WidgetDimension): CSSStyleDeclaration {
  renderWithProviders(
    <WidgetContainer geometry={{ row: 0, col: 0, dimension }}>
      <p>Inside</p>
    </WidgetContainer>,
  );
  return getComputedStyle(screen.getByText("Inside").parentElement!);
}

describe("WidgetContainer", () => {
  it("is as tall as the rows the widget takes, and scrolls inside", () => {
    const style = container(WidgetDimension.DIM_2X1);

    expect(style.height).toBe("448px");
    expect(style.overflowY).toBe("scroll");
  });

  it("grows a flexible widget from one row to as many as it takes", () => {
    const style = container(WidgetDimension.DIM_3X1_SMALL_SCREEN_FLEX);

    expect(style.height).toBe("");
    expect(style.minHeight).toBe("224px");
    expect(style.maxHeight).toBe("672px");
  });

  it("lets a widget that runs to the bottom be as tall as it needs", () => {
    const style = container(WidgetDimension.DIM_KX1);

    expect(style.height).toBe("");
    expect(style.overflowY).toBe("");
  });
});

describe("WidgetFeatureNotAvailableBanner", () => {
  it("names the features to turn on, and where", () => {
    renderWithProviders(
      <WidgetFeatureNotAvailableBanner
        widgetType={WidgetType.HABIT_INBOX_TASKS}
        missingWorkspaceFeatures={[WorkspaceFeature.HABITS]}
        missingUserFeatures={[UserFeature.GAMIFICATION]}
      />,
    );

    expect(screen.getByText("Habit Tasks Not Available")).toBeTruthy();
    expect(
      screen.getByText(
        /requires the following features to be enabled: Habits, Gamification$/u,
      ),
    ).toBeTruthy();
    expect(
      screen
        .getByRole("link", { name: "Enable Workspace Features" })
        .getAttribute("href"),
    ).toBe("/app/workspace/settings");
    expect(
      screen
        .getByRole("link", { name: "Enable User Features" })
        .getAttribute("href"),
    ).toBe("/app/workspace/account");
  });

  it("links only to where the missing features are", () => {
    renderWithProviders(
      <WidgetFeatureNotAvailableBanner
        widgetType={WidgetType.HABIT_INBOX_TASKS}
        missingWorkspaceFeatures={[WorkspaceFeature.HABITS]}
        missingUserFeatures={[]}
      />,
    );

    expect(
      screen.queryByRole("link", { name: "Enable User Features" }),
    ).toBeNull();
  });
});

describe("getDeterministicRandomElement", () => {
  it("picks the same element for the same day", () => {
    const items = ["a", "b", "c", "d", "e"];
    const day = "2026-06-15" as ADate;

    expect(getDeterministicRandomElement(items, day)).toBe(
      getDeterministicRandomElement([...items], day),
    );
    expect(
      getDeterministicRandomElement(items, "2026-06-16" as ADate),
    ).not.toBe(getDeterministicRandomElement(items, day));
  });

  it("picks apart days written with the same digits", () => {
    const items = Array.from({ length: 100 }, (_, i) => i);

    expect(
      getDeterministicRandomElement(items, "2026-06-15" as ADate),
    ).not.toBe(getDeterministicRandomElement(items, "2026-05-16" as ADate));
  });

  it("refuses an empty list", () => {
    expect(() =>
      getDeterministicRandomElement([], "2026-06-15" as ADate),
    ).toThrow("Cannot select random element from empty array");
  });
});
