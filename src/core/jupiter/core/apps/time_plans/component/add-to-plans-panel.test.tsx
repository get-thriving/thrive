import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { AddToPlansPanel } from "#/core/apps/time_plans/component/add-to-plans-panel";
import { aTimePlan } from "#/core/apps/time_plans/testing/time-plan";
import { renderWithProviders } from "#/core/testing/render";

// This week's, last week's, and the quarter's, which the chore is in already.
const THIS_WEEK = aTimePlan("1", { name: "This week" as never });
const LAST_WEEK = aTimePlan("2", {
  name: "Last week" as never,
  start_date: "2026-06-08" as never,
  end_date: "2026-06-14" as never,
});
const THE_QUARTER = aTimePlan("3", {
  name: "The quarter" as never,
  start_date: "2026-04-01" as never,
  end_date: "2026-06-30" as never,
});

function show(
  actionData: Parameters<typeof AddToPlansPanel>[0]["actionData"] = undefined,
) {
  return renderWithProviders(
    <AddToPlansPanel
      id="add-chore-to-plans"
      targetRefId="5"
      returnLocation="/app/workspace/apps/chores/chores/5"
      inputsEnabled
      actionData={actionData}
      timePlans={[THIS_WEEK, LAST_WEEK, THE_QUARTER].map((time_plan) => ({
        time_plan,
      }))}
      timePlanActivities={[{ time_plan: THE_QUARTER }]}
    />,
  );
}

function picked(): string {
  return (
    document.querySelector(
      'input[name="targetTimePlanRefIds"]',
    ) as HTMLInputElement
  ).value;
}

function inList(id: string): string[] {
  const list = document.getElementById(id) as HTMLElement;
  return [...list.querySelectorAll("[data-strata-item]")].map(
    (card) => card.textContent ?? "",
  );
}

describe("the panel that adds something to time plans", () => {
  it("lists the active plans, then all of them", () => {
    show();

    expect(screen.getByText("Active Time Plans")).toBeTruthy();
    const all = inList("all-time-plans");
    expect(all).toHaveLength(3);
    expect(all.some((text) => text.includes("Last week"))).toBe(true);
    expect(screen.getAllByText("Last week")).toHaveLength(1);
    expect(screen.getAllByText("This week")).toHaveLength(2);
  });

  it("starts with a must do to finish", () => {
    show();

    expect(
      (document.querySelector('input[name="kind"]') as HTMLInputElement).value,
    ).toBe("finish");
    expect(
      (document.querySelector('input[name="feasability"]') as HTMLInputElement)
        .value,
    ).toBe("must-do");
  });

  it("picks a plan, and unpicks it", async () => {
    const { user } = show();

    await user.click(screen.getByText("Last week"));
    await user.click(screen.getAllByText("This week")[0]);
    expect(picked().split(",").sort()).toEqual(["1", "2"]);

    await user.click(screen.getAllByText("This week")[1]);
    expect(picked()).toBe("2");
  });

  it("leaves a plan it is in already as it is", async () => {
    const { user } = show();

    await user.click(screen.getAllByText("The quarter")[0]);

    expect(picked()).toBe("");
  });

  it("shows what the WebAPI refused", () => {
    show({
      theType: "some-error-no-data",
      globalError: "No can do",
      fieldErrors: {},
    } as never);

    expect(screen.getByText("No can do")).toBeTruthy();
  });
});
