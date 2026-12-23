import type { ADate, AspectSummary, EntityId } from "@jupiter/webapi-client";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import type { ComponentProps } from "react";
import { describe, expect, it } from "vitest";

import { ChorePropertiesEditor } from "#/core/apps/chores/component/properties-editor";
import { aChore, aChoreStack } from "#/core/apps/chores/testing/chore";
import { aLifePlan, anAspect } from "#/core/apps/life_plan/testing/life-plan";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

type Props = ComponentProps<typeof ChorePropertiesEditor>;

const STACKS = [
  aChoreStack("4", "Morning"),
  aChoreStack("6", "Evening"),
  aChoreStack("5", "Weekend", RecurringTaskPeriod.WEEKLY),
];

const CHORE = aChore("3", "Water the plants", {
  stack_ref_id: "4" as EntityId,
  must_do: true,
  end_at_date: "2026-12-31" as ADate,
});

function show(overrides: Partial<Props> = {}) {
  return renderWithProviders(
    <ChorePropertiesEditor
      title="Properties"
      topLevelInfo={makeTopLevelInfo()}
      lifePlan={aLifePlan()}
      allAspects={[anAspect("1", "Life", null)] as AspectSummary[]}
      allChapters={[]}
      allGoals={[]}
      allMilestones={[]}
      allTags={[]}
      tags={[]}
      allContacts={[]}
      contacts={[]}
      inputsEnabled={true}
      chore={CHORE}
      allStacks={STACKS}
      {...overrides}
    />,
  );
}

function input(name: string): HTMLInputElement | null {
  return document.querySelector<HTMLInputElement>(`input[name='${name}']`);
}

function intents(): string[] {
  return screen
    .getAllByRole("button")
    .filter((button) => button.getAttribute("name") === "intent")
    .map((button) => button.getAttribute("value")!);
}

describe("ChorePropertiesEditor", () => {
  it("shows the chore", async () => {
    show();

    expect(await screen.findByText("Properties")).toBeTruthy();
    expect(input("refId")!.value).toBe("3");
    expect(input("name")!.value).toBe("Water the plants");
    expect(input("stack")!.value).toBe("4");
    expect(input("period")!.value).toBe(RecurringTaskPeriod.DAILY);
    expect(input("mustDo")!.checked).toBe(true);
    expect(input("suspended")!.checked).toBe(false);
    expect(input("endAtDate")!.value).toBe("2026-12-31");
    expect(intents()).toEqual(["update", "gen"]);
  });

  it("moves the chore to another stack of its period", async () => {
    const { user } = show();

    await user.click(await screen.findByRole("combobox", { name: "Stack" }));
    const options = await screen.findAllByRole("option");
    expect(options.map((option) => option.textContent)).toEqual([
      expect.stringContaining("Evening"),
      expect.stringContaining("Morning"),
    ]);
    await user.click(screen.getByRole("option", { name: /Evening/u }));

    expect(input("stack")!.value).toBe("6");
  });

  it("takes the chore out of its stack", async () => {
    const { user } = show();

    await user.click(await screen.findByRole("combobox", { name: "Stack" }));
    await user.click(screen.getByRole("button", { name: "Clear" }));

    expect(input("stack")!.value).toBe("");
    expect(
      (screen.getByRole("combobox", { name: "Stack" }) as HTMLInputElement)
        .value,
    ).toBe("");
  });

  it("prefixes its fields and intents, and can leave out generating", async () => {
    show({
      namePrefix: "chore",
      intentPrefix: "chore",
      showGen: false,
      showLinkToChore: true,
    });

    await screen.findByText("Properties");
    expect(input("choreRefId")!.value).toBe("3");
    expect(input("choreMustDo")).toBeTruthy();
    expect(intents()).toEqual(["chore-update"]);
    expect(
      screen.getByRole("link", { name: "Chore" }).getAttribute("href"),
    ).toBe("/app/workspace/apps/chores/chores/3");
  });

  it("can't be changed with inputs off", async () => {
    show({ inputsEnabled: false });

    await screen.findByText("Properties");
    expect(input("mustDo")!.disabled).toBe(true);
    expect(input("suspended")!.disabled).toBe(true);
    expect(
      (screen.getByRole("combobox", { name: "Stack" }) as HTMLInputElement)
        .disabled,
    ).toBe(true);
  });
});
