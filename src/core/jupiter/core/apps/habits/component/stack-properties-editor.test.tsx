import type { AspectSummary, EntityId } from "@jupiter/webapi-client";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import type { ComponentProps } from "react";
import { describe, expect, it } from "vitest";

import { HabitStackPropertiesEditor } from "#/core/apps/habits/component/stack-properties-editor";
import { aHabit, aHabitStack } from "#/core/apps/habits/testing/habit";
import { aLifePlan, anAspect } from "#/core/apps/life_plan/testing/life-plan";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

type Props = ComponentProps<typeof HabitStackPropertiesEditor>;

const STRETCH = aHabit("3", "Stretch");
const READ = aHabit("4", "Read");
const CALL = aHabit("5", "Call home", {
  gen_params: { ...STRETCH.gen_params, period: RecurringTaskPeriod.MONTHLY },
});

function show(overrides: Partial<Props> = {}) {
  return renderWithProviders(
    <HabitStackPropertiesEditor
      title="Properties"
      topLevelInfo={makeTopLevelInfo()}
      lifePlan={aLifePlan()}
      allAspects={[anAspect("1", "Life", null)] as AspectSummary[]}
      allChapters={[]}
      allGoals={[]}
      allMilestones={[]}
      allHabits={[STRETCH, READ, CALL]}
      habits={[STRETCH]}
      allTags={[]}
      tags={[]}
      allContacts={[]}
      contacts={[]}
      inputsEnabled={true}
      habitStack={aHabitStack("8", "Morning", RecurringTaskPeriod.DAILY, {
        aspect_ref_id: "1" as EntityId,
      })}
      {...overrides}
    />,
  );
}

function input(name: string): HTMLInputElement | null {
  return document.querySelector<HTMLInputElement>(`input[name='${name}']`);
}

describe("HabitStackPropertiesEditor", () => {
  it("shows the stack, its period and its habits", async () => {
    show();

    expect(await screen.findByText("Properties")).toBeTruthy();
    expect(input("refId")!.value).toBe("8");
    expect(input("name")!.value).toBe("Morning");
    expect(input("habitRefIds")!.value).toBe("3");
    expect(input("aspect")!.value).toBe("1");
    const daily = screen.getByRole("button", { name: "Daily" });
    expect(daily).toHaveAttribute("aria-pressed", "true");
    expect(daily).toBeDisabled();
  });

  it("adds only habits of its period", async () => {
    const { user } = show();

    await user.click(await screen.findByRole("combobox", { name: "Habits" }));
    expect(
      (await screen.findAllByRole("option")).map(
        (option) => option.textContent,
      ),
    ).toEqual(["Read Daily"]);
    await user.click(screen.getByRole("option", { name: /Read/u }));

    expect(input("habitRefIds")!.value).toBe("3,4");
  });

  it("prefixes its fields and intents, and links to the stack", async () => {
    show({
      namePrefix: "stack",
      intentPrefix: "stack",
      showLinkToHabitStack: true,
    });

    await screen.findByText("Properties");
    expect(input("stackRefId")!.value).toBe("8");
    expect(input("stackHabitRefIds")!.value).toBe("3");
    expect(
      screen.getByRole("button", { name: "Save" }).getAttribute("value"),
    ).toBe("stack-update");
    expect(
      screen.getByRole("link", { name: "Habit Stack" }).getAttribute("href"),
    ).toBe("/app/workspace/apps/habits/stacks/8");
  });
});
