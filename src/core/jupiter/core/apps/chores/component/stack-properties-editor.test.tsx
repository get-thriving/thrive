import type { AspectSummary, EntityId } from "@jupiter/webapi-client";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import type { ComponentProps } from "react";
import { describe, expect, it } from "vitest";

import { ChoreStackPropertiesEditor } from "#/core/apps/chores/component/stack-properties-editor";
import { aChore, aChoreStack } from "#/core/apps/chores/testing/chore";
import { aLifePlan, anAspect } from "#/core/apps/life_plan/testing/life-plan";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

type Props = ComponentProps<typeof ChoreStackPropertiesEditor>;

const PLANTS = aChore("3", "Water the plants");
const PORCH = aChore("4", "Sweep the porch");
const GUTTERS = aChore("5", "Clean the gutters", {
  gen_params: { ...PLANTS.gen_params, period: RecurringTaskPeriod.MONTHLY },
});

function show(overrides: Partial<Props> = {}) {
  return renderWithProviders(
    <ChoreStackPropertiesEditor
      title="Properties"
      topLevelInfo={makeTopLevelInfo()}
      lifePlan={aLifePlan()}
      allAspects={[anAspect("1", "Life", null)] as AspectSummary[]}
      allChapters={[]}
      allGoals={[]}
      allMilestones={[]}
      allChores={[PLANTS, PORCH, GUTTERS]}
      chores={[PLANTS]}
      allTags={[]}
      tags={[]}
      allContacts={[]}
      contacts={[]}
      inputsEnabled={true}
      choreStack={aChoreStack("8", "Morning", RecurringTaskPeriod.DAILY, {
        aspect_ref_id: "1" as EntityId,
      })}
      {...overrides}
    />,
  );
}

function input(name: string): HTMLInputElement | null {
  return document.querySelector<HTMLInputElement>(`input[name='${name}']`);
}

describe("ChoreStackPropertiesEditor", () => {
  it("shows the stack, its period and its chores", async () => {
    show();

    expect(await screen.findByText("Properties")).toBeTruthy();
    expect(input("refId")!.value).toBe("8");
    expect(input("name")!.value).toBe("Morning");
    expect(input("choreRefIds")!.value).toBe("3");
    expect(input("aspect")!.value).toBe("1");
    const daily = screen.getByRole("button", { name: "Daily" });
    expect(daily).toHaveAttribute("aria-pressed", "true");
    expect(daily).toBeDisabled();
  });

  it("adds only chores of its period", async () => {
    const { user } = show();

    await user.click(await screen.findByRole("combobox", { name: "Chores" }));
    expect(
      (await screen.findAllByRole("option")).map(
        (option) => option.textContent,
      ),
    ).toEqual(["Sweep the porch Daily"]);
    await user.click(screen.getByRole("option", { name: /Sweep the porch/u }));

    expect(input("choreRefIds")!.value).toBe("3,4");
  });

  it("prefixes its fields and intents, and links to the stack", async () => {
    show({
      namePrefix: "stack",
      intentPrefix: "stack",
      showLinkToChoreStack: true,
    });

    await screen.findByText("Properties");
    expect(input("stackRefId")!.value).toBe("8");
    expect(input("stackChoreRefIds")!.value).toBe("3");
    expect(
      screen.getByRole("button", { name: "Save" }).getAttribute("value"),
    ).toBe("stack-update");
    expect(
      screen.getByRole("link", { name: "Chore Stack" }).getAttribute("href"),
    ).toBe("/app/workspace/apps/chores/stacks/8");
  });
});
