import type { Aspect, Goal, Tag } from "@jupiter/webapi-client";
import { RecurringTaskPeriod, WorkspaceFeature } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import type { ComponentProps } from "react";
import { describe, expect, it } from "vitest";

import {
  aGoal,
  aLifePlan,
  anAspect,
} from "#/core/apps/life_plan/testing/life-plan";
import { TimePlanEditor } from "#/core/apps/time_plans/component/editor";
import { PLAN } from "#/core/apps/time_plans/testing/plan-world";
import { aFieldError } from "#/core/infra/action-result";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

type Props = ComponentProps<typeof TimePlanEditor>;

const WORK_TAG = { ref_id: "9", name: "Work" } as Tag;
const ASPECTS = [
  anAspect("1", "Life", null, ["2"]),
  anAspect("2", "Work", "1"),
];
const WORK = { ref_id: "2", name: "Work" } as Aspect;
const SHIP = aGoal("10", "Ship the release", "2") as unknown as Goal;

function input(name: string): HTMLInputElement {
  return document.querySelector<HTMLInputElement>(`input[name='${name}']`)!;
}

function show(overrides: Partial<Props> = {}, closed: WorkspaceFeature[] = []) {
  const topLevelInfo = makeTopLevelInfo({ workspace: aWorkspace(closed) });
  return renderWithProviders(
    <TimePlanEditor
      timePlan={PLAN}
      tags={[WORK_TAG]}
      allTags={[WORK_TAG]}
      aspects={[WORK]}
      chapters={[]}
      goals={[SHIP]}
      lifePlan={aLifePlan()}
      allAspects={ASPECTS}
      allChapters={[]}
      allGoals={[aGoal("10", "Ship the release", "2")]}
      allMilestones={[]}
      inputsEnabled
      corePropertyEditable
      topLevelInfo={topLevelInfo}
      {...overrides}
    />,
    { topLevelInfo },
  );
}

describe("TimePlanEditor", () => {
  it("changes the date and period of a plan one made", async () => {
    show({ actionResult: aFieldError("/period", "Pick a period") });

    expect(await screen.findByText("Pick a period")).toBeTruthy();
    expect(input("rightNow").value).toBe("2026-06-15");
    expect(input("rightNow")).toBeEnabled();
    expect(input("period").value).toBe(RecurringTaskPeriod.WEEKLY);
    const change = screen.getByRole("button", { name: "Change Time Config" });
    expect(change).toBeEnabled();
    expect(change.getAttribute("value")).toBe("change-time-config");
  });

  it("links the plan to its aspects and goals, as many as the life plan allows", async () => {
    show();

    await screen.findByText("Properties");
    expect(input("aspectRefIds").value).toBe("2");
    expect(input("goalRefIds").value).toBe("10");
    expect(document.getElementById("aspectRefIds")).toBeEnabled();
    expect(screen.getAllByText("Select up to 3.").length).toBe(3);
  });

  it("keeps the date and period of a generated plan, which still has its time config changed for it", async () => {
    show({ corePropertyEditable: false });

    await screen.findByText("Properties");
    expect(input("rightNow")).toBeDisabled();
    const change = screen.getByRole("button", { name: "Change Time Config" });
    expect(change).toBeEnabled();
    expect(change.getAttribute("value")).toBe(
      "change-time-config-for-generated",
    );
  });

  it("shows the aspects of a plan shared from another workspace, but keeps them", async () => {
    show({
      aspects: [{ ref_id: "77", name: "Their work" } as Aspect],
      goals: [],
    });

    await screen.findByText("Properties");
    expect(input("aspectRefIds").value).toBe("77");
    expect(document.getElementById("aspectRefIds")).toBeDisabled();
    expect(document.getElementById("goalRefIds")).toBeDisabled();
  });

  it("leaves out the life plan when the workspace has it off", async () => {
    show({}, [WorkspaceFeature.LIFE_PLAN]);

    await screen.findByText("Properties");
    expect(input("aspectRefIds")).toBeNull();
  });

  it("changes nothing when inputs are off", async () => {
    show({ inputsEnabled: false });

    await screen.findByText("Properties");
    expect(input("rightNow")).toBeDisabled();
    expect(
      screen.getByRole("button", { name: "Change Time Config" }),
    ).toBeDisabled();
  });
});
