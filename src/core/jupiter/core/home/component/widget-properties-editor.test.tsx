import type { EntityId } from "@jupiter/webapi-client";
import {
  EmptyHomeWidgetProperties,
  KeyBigPlansProgressHomeWidgetProperties,
  KeyHabitsStreaksHomeWidgetProperties,
  WidgetType,
} from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { aBigPlan } from "#/core/apps/big_plans/testing/big-plan";
import { aHabit } from "#/core/apps/habits/testing/habit";
import { WidgetPropertiesEditor } from "#/core/home/component/widget-properties-editor";
import { renderWithProviders } from "#/core/testing/render";

function field(name: string): HTMLInputElement | null {
  return document.querySelector<HTMLInputElement>(`input[name='${name}']`);
}

describe("WidgetPropertiesEditor", () => {
  it("picks the habits of a key habits widget", async () => {
    renderWithProviders(
      <WidgetPropertiesEditor
        widgetType={WidgetType.KEY_HABITS_STREAKS}
        properties={{
          kind: KeyHabitsStreaksHomeWidgetProperties.kind.KEY_HABITS_STREAKS,
          habit_ref_ids: ["5" as EntityId],
        }}
        allHabits={[aHabit("5", "Run"), aHabit("6", "Read")]}
        allBigPlans={[]}
        inputsEnabled
      />,
    );

    expect(field("propertiesKind")!.value).toBe(
      KeyHabitsStreaksHomeWidgetProperties.kind.KEY_HABITS_STREAKS,
    );
    expect(
      await screen.findByRole("button", { name: "Remove Run" }),
    ).toBeTruthy();
    expect(field("habitRefIds")!.value).toBe("5");
  });

  it("picks the big plans of a key big plans widget", async () => {
    renderWithProviders(
      <WidgetPropertiesEditor
        widgetType={WidgetType.KEY_BIG_PLANS_PROGRESS}
        properties={{
          kind: KeyBigPlansProgressHomeWidgetProperties.kind
            .KEY_BIG_PLANS_PROGRESS,
          big_plan_ref_ids: ["3" as EntityId],
        }}
        allHabits={[]}
        allBigPlans={[aBigPlan("3", "Move house")]}
        inputsEnabled
      />,
    );

    expect(field("propertiesKind")!.value).toBe(
      KeyBigPlansProgressHomeWidgetProperties.kind.KEY_BIG_PLANS_PROGRESS,
    );
    expect(field("bigPlanRefIds")!.value).toBe("3");
  });

  it("has nothing for a widget with no properties", () => {
    const { container } = renderWithProviders(
      <WidgetPropertiesEditor
        widgetType={WidgetType.MOTD}
        properties={{ kind: EmptyHomeWidgetProperties.kind.EMPTY }}
        allHabits={[]}
        allBigPlans={[]}
        inputsEnabled
      />,
    );

    expect(container.textContent).toBe("");
    expect(field("propertiesKind")).toBeNull();
  });
});
