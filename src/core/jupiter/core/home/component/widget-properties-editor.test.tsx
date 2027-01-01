import type { EntityId } from "@jupiter/webapi-client";
import {
  EmptyHomeWidgetProperties,
  InitiativeHomeWidgetProperties,
  KeyBigPlansProgressHomeWidgetProperties,
  KeyHabitsStreaksHomeWidgetProperties,
  WidgetType,
} from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { aBigPlan } from "#/core/apps/big_plans/testing/big-plan";
import { aHabit } from "#/core/apps/habits/testing/habit";
import { anInitiative } from "#/core/apps/initiatives/testing/initiative";
import {
  WidgetPropertiesEditor,
  widgetPropertiesFields,
  widgetPropertiesRefIds,
} from "#/core/home/component/widget-properties-editor";
import { buildInitiativeWidgetProperties } from "#/core/home/sub/widget/root";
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
        allInitiatives={[]}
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
        allInitiatives={[]}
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
        allInitiatives={[]}
        inputsEnabled
      />,
    );

    expect(container.textContent).toBe("");
    expect(field("propertiesKind")).toBeNull();
  });
});

describe("widgetPropertiesRefIds", () => {
  it("reads the list of each kind of widget, and none of the others", () => {
    expect(
      widgetPropertiesRefIds(WidgetType.KEY_HABITS_STREAKS, {
        kind: KeyHabitsStreaksHomeWidgetProperties.kind.KEY_HABITS_STREAKS,
        habit_ref_ids: ["5" as EntityId],
      }),
    ).toEqual(["5"]);
    expect(
      widgetPropertiesRefIds(WidgetType.KEY_BIG_PLANS_PROGRESS, {
        kind: KeyBigPlansProgressHomeWidgetProperties.kind
          .KEY_BIG_PLANS_PROGRESS,
        big_plan_ref_ids: ["3" as EntityId],
      }),
    ).toEqual(["3"]);
    expect(
      widgetPropertiesRefIds(
        WidgetType.INITIATIVE,
        buildInitiativeWidgetProperties("2"),
      ),
    ).toEqual(["2"]);
    expect(
      widgetPropertiesRefIds(
        WidgetType.INITIATIVE,
        buildInitiativeWidgetProperties(null),
      ),
    ).toEqual([]);
    expect(
      widgetPropertiesRefIds(WidgetType.MOTD, {
        kind: EmptyHomeWidgetProperties.kind.EMPTY,
      }),
    ).toEqual([]);
  });
});

describe("widgetPropertiesFields", () => {
  it("sends the list in the field of its kind", () => {
    expect(
      widgetPropertiesFields(WidgetType.KEY_HABITS_STREAKS, [
        "5",
        "6",
      ] as EntityId[]),
    ).toEqual({
      propertiesKind:
        KeyHabitsStreaksHomeWidgetProperties.kind.KEY_HABITS_STREAKS,
      habitRefIds: "5,6",
    });
    expect(
      widgetPropertiesFields(WidgetType.KEY_BIG_PLANS_PROGRESS, [
        "3",
      ] as EntityId[]),
    ).toEqual({
      propertiesKind:
        KeyBigPlansProgressHomeWidgetProperties.kind.KEY_BIG_PLANS_PROGRESS,
      bigPlanRefIds: "3",
    });
    expect(widgetPropertiesFields(WidgetType.INITIATIVE, ["2"])).toEqual({
      propertiesKind: InitiativeHomeWidgetProperties.kind.INITIATIVE,
      initiativeRefId: "2",
    });
    expect(widgetPropertiesFields(WidgetType.INITIATIVE, [])).toMatchObject({
      initiativeRefId: "",
    });
  });
});

describe("WidgetPropertiesEditor's changes", () => {
  it.each([
    [
      WidgetType.KEY_HABITS_STREAKS,
      {
        kind: KeyHabitsStreaksHomeWidgetProperties.kind.KEY_HABITS_STREAKS,
        habit_ref_ids: ["5" as EntityId],
      },
      "Remove Run",
    ],
    [
      WidgetType.KEY_BIG_PLANS_PROGRESS,
      {
        kind: KeyBigPlansProgressHomeWidgetProperties.kind
          .KEY_BIG_PLANS_PROGRESS,
        big_plan_ref_ids: ["3" as EntityId],
      },
      "Remove Move house",
    ],
  ])(
    "hands on the whole list of a %s widget as it changes",
    async (widgetType, properties, remove) => {
      const onChange = vi.fn();
      const { user } = renderWithProviders(
        <WidgetPropertiesEditor
          widgetType={widgetType}
          properties={properties}
          allHabits={[aHabit("5", "Run")]}
          allBigPlans={[aBigPlan("3", "Move house")]}
          allInitiatives={[]}
          inputsEnabled
          onChange={onChange}
        />,
      );

      await user.click(await screen.findByRole("button", { name: remove }));
      expect(onChange).toHaveBeenLastCalledWith([]);
    },
  );
});

describe("the initiative of a widget", () => {
  it("is handed on as a list of the one picked, or of none", async () => {
    const onChange = vi.fn();
    const { user } = renderWithProviders(
      <WidgetPropertiesEditor
        widgetType={WidgetType.INITIATIVE}
        properties={buildInitiativeWidgetProperties(null)}
        allHabits={[]}
        allBigPlans={[]}
        allInitiatives={[anInitiative("2", "Health")]}
        inputsEnabled
        onChange={onChange}
      />,
    );

    expect(field("propertiesKind")!.value).toBe(
      InitiativeHomeWidgetProperties.kind.INITIATIVE,
    );
    await user.click(await screen.findByRole("combobox"));
    await user.click(await screen.findByRole("option", { name: "Health" }));
    expect(onChange).toHaveBeenLastCalledWith(["2"]);
    await user.click(screen.getByRole("button", { name: "Clear" }));
    expect(onChange).toHaveBeenLastCalledWith([]);
  });
});
