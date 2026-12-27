import type { ADate, EntityId, TimePlan } from "@jupiter/webapi-client";
import { WorkspaceFeature } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import type { ComponentProps } from "react";
import { describe, expect, it } from "vitest";

import type { BigPlanInboxTaskCreateFormData } from "#/core/apps/big_plans/component/inbox-task-create-form";
import { BigPlanInboxTaskCreateForm } from "#/core/apps/big_plans/component/inbox-task-create-form";
import { aBigPlan } from "#/core/apps/big_plans/testing/big-plan";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

const MOVE = aBigPlan("3", "Move house", {
  actionable_date: "2026-07-01" as ADate,
  due_date: "2026-08-01" as ADate,
});

const WEEK = {
  ref_id: "5" as EntityId,
  start_date: "2026-06-15" as ADate,
  end_date: "2026-06-21" as ADate,
} as TimePlan;

function show(
  data: Partial<BigPlanInboxTaskCreateFormData> = {},
  closed: WorkspaceFeature[] = [],
  actionResult?: ComponentProps<
    typeof BigPlanInboxTaskCreateForm
  >["actionResult"],
) {
  const topLevelInfo = makeTopLevelInfo({ workspace: aWorkspace(closed) });
  return renderWithProviders(
    <BigPlanInboxTaskCreateForm
      topLevelInfo={topLevelInfo}
      inputsEnabled={true}
      actionResult={actionResult}
      bigPlan={MOVE}
      timePlan={null}
      {...data}
    />,
    { topLevelInfo },
  );
}

function input(name: string): HTMLInputElement | null {
  return document.querySelector<HTMLInputElement>(`input[name='${name}']`);
}

describe("BigPlanInboxTaskCreateForm", () => {
  it("starts at the name, and keeps the rest under More fields", async () => {
    const { user } = show();

    expect(await screen.findByLabelText("Name")).toHaveFocus();
    const more = screen.getByRole("button", { name: "More fields" });
    expect(more).toHaveAttribute("aria-expanded", "false");
    await user.click(more);
    expect(
      screen.getByRole("button", { name: "Fewer fields" }),
    ).toHaveAttribute("aria-expanded", "true");
  });

  it("opens the rest when the WebAPI refused one of them", async () => {
    show({}, [], {
      theType: "some-error-no-data",
      globalError: null,
      fieldErrors: { "/due_date": "Nope" },
    });

    expect(
      await screen.findByRole("button", { name: "Fewer fields" }),
    ).toBeTruthy();
  });

  it("runs a new task over its big plan's dates", async () => {
    show();

    expect(
      await screen.findByText("New Inbox Task for Move house"),
    ).toBeTruthy();
    expect(input("actionableDate")!.value).toBe("2026-07-01");
    expect(input("dueDate")!.value).toBe("2026-08-01");
    expect(input("timePlanActivityKind")).toBeNull();
  });

  it("runs it over the time plan it is made in, as one of its activities", async () => {
    show({ timePlan: WEEK });

    await screen.findByText("New Inbox Task for Move house");
    expect(input("actionableDate")!.value).toBe("2026-06-15");
    expect(input("dueDate")!.value).toBe("2026-06-21");
    expect(input("timePlanActivityKind")).toBeTruthy();
  });

  it("asks nothing of a time plan when time plans are off", async () => {
    show({ timePlan: WEEK }, [WorkspaceFeature.TIME_PLANS]);

    await screen.findByText("New Inbox Task for Move house");
    expect(input("timePlanActivityKind")).toBeNull();
  });
});
