import type { EntityId } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { DateTime } from "luxon";
import { useState } from "react";
import { describe, expect, it, vi } from "vitest";

import { LifePlanAssociations } from "#/core/apps/life_plan/components/life-plan-associations";
import {
  aChapter,
  aGoal,
  anAspect,
} from "#/core/apps/life_plan/testing/life-plan";
import { renderWithProviders } from "#/core/testing/render";

const ASPECTS = [
  anAspect("1", "Life", null, ["2", "3"]),
  anAspect("2", "Health", "1"),
  anAspect("3", "Work", "1"),
];
const CHAPTERS = [
  aChapter("6", "First job", "3", "absolute-year 2012", "absolute-year 2020"),
  aChapter("7", "Marathons", "2", "absolute-year 2015", "present"),
];
const GOALS = [aGoal("1", "Run", "2"), aGoal("3", "Promotion", "3")];

const BIRTHDAY = DateTime.fromISO("1990-03-12");
const TODAY = DateTime.fromISO("2026-06-15");

function input(name: string): string {
  return document.querySelector<HTMLInputElement>(`input[name='${name}']`)!
    .value;
}

// How an editor uses it: it keeps the aspect, and gives the defaults of the
// entity being edited.
function Editor(props: { chapterOnlyForSelectedAspect?: boolean }) {
  const [aspect, setAspect] = useState<EntityId>("3" as EntityId);
  return (
    <LifePlanAssociations
      inputsEnabled
      allAspects={ASPECTS}
      aspectValue={aspect}
      onAspectChange={setAspect}
      aspectDefaultValue={"3" as EntityId}
      allChapters={CHAPTERS}
      chapterDefaultValue={"6" as EntityId}
      chapterOnlyForSelectedAspect={props.chapterOnlyForSelectedAspect}
      allGoals={GOALS}
      goalDefaultValue={"3" as EntityId}
      birthday={BIRTHDAY}
      today={TODAY}
      allMilestones={[]}
    />
  );
}

describe("LifePlanAssociations", () => {
  it("starts at the root aspect, with no chapter or goal", async () => {
    renderWithProviders(
      <LifePlanAssociations
        inputsEnabled
        allAspects={ASPECTS}
        allChapters={CHAPTERS}
        allGoals={GOALS}
        birthday={BIRTHDAY}
        today={TODAY}
        allMilestones={[]}
      />,
    );

    expect(await screen.findByRole("combobox", { name: "Aspect" })).toHaveValue(
      "Life",
    );
    expect(input("aspect")).toBe("1");
    expect(input("chapter")).toBe("");
    expect(input("goal")).toBe("");
  });

  it("drops the chapter and goal of the aspect that was, when another is picked", async () => {
    const { user } = renderWithProviders(<Editor />);

    expect(
      await screen.findByRole("combobox", { name: "Chapter" }),
    ).toHaveValue("First job");
    expect(input("goal")).toBe("3");

    await user.click(screen.getByRole("combobox", { name: "Aspect" }));
    await user.click(screen.getByRole("option", { name: "- Health" }));

    expect(input("aspect")).toBe("2");
    expect(input("chapter")).toBe("");
    expect(input("goal")).toBe("");
    // And offers the new aspect's.
    await user.click(screen.getByRole("combobox", { name: "Goal" }));
    expect(
      screen.getAllByRole("option").map((option) => option.textContent),
    ).toEqual([" Run"]);
  });

  it("moves to the aspect of a chapter of another, when chapters are not kept to the aspect", async () => {
    const onGoalChange = vi.fn();
    const { user } = renderWithProviders(
      <LifePlanAssociations
        inputsEnabled
        aspectName="a"
        chapterName="c"
        goalName="g"
        allAspects={ASPECTS}
        aspectDefaultValue={"3" as EntityId}
        allChapters={CHAPTERS}
        chapterOnlyForSelectedAspect={false}
        allGoals={GOALS}
        goalDefaultValue={"3" as EntityId}
        onGoalChange={onGoalChange}
        birthday={BIRTHDAY}
        today={TODAY}
        allMilestones={[]}
      />,
    );

    await user.click(await screen.findByRole("combobox", { name: "Chapter" }));
    await user.click(screen.getByRole("option", { name: "Marathons" }));

    expect(input("c")).toBe("7");
    expect(input("a")).toBe("2");
    expect(input("g")).toBe("");
    expect(onGoalChange).toHaveBeenCalledWith(null);
  });
});
