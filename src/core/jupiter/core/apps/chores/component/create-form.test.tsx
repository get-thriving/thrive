import type { AspectSummary, EntityId, TimePlan } from "@jupiter/webapi-client";
import { RecurringTaskPeriod, WorkspaceFeature } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import type { ComponentProps } from "react";
import { describe, expect, it } from "vitest";

import type { ChoreCreateFormData } from "#/core/apps/chores/component/create-form";
import { ChoreCreateForm } from "#/core/apps/chores/component/create-form";
import { aChoreStack } from "#/core/apps/chores/testing/chore";
import { aLifePlan, anAspect } from "#/core/apps/life_plan/testing/life-plan";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";
import { aFieldError } from "#/core/infra/action-result";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

const ROOT = anAspect("1", "Life", null) as AspectSummary;
const STACKS = [
  aChoreStack("4", "Morning"),
  aChoreStack("5", "Weekend", RecurringTaskPeriod.WEEKLY),
];

function show(
  data: Partial<ChoreCreateFormData> = {},
  props: Partial<ComponentProps<typeof ChoreCreateForm>> = {},
  closed: WorkspaceFeature[] = [],
) {
  const topLevelInfo = makeTopLevelInfo({ workspace: aWorkspace(closed) });
  return renderWithProviders(
    <ChoreCreateForm
      topLevelInfo={topLevelInfo}
      inputsEnabled={true}
      actionResult={undefined}
      rootAspect={ROOT}
      lifePlan={aLifePlan()}
      allAspects={[ROOT]}
      allChapters={[]}
      allGoals={[]}
      allMilestones={[]}
      allStacks={STACKS}
      timePlan={null}
      {...data}
      {...props}
    />,
    { topLevelInfo },
  );
}

function valueOf(name: string): string | undefined {
  return document.querySelector<HTMLInputElement>(`input[name='${name}']`)
    ?.value;
}

describe("ChoreCreateForm", () => {
  it("starts a daily chore under the root aspect, in no stack", async () => {
    show();

    expect(await screen.findByText("New Chore")).toBeTruthy();
    expect(valueOf("aspect")).toBe("1");
    expect(valueOf("period")).toBe(RecurringTaskPeriod.DAILY);
    expect(valueOf("stack")).toBe("");
    expect(screen.queryByText("Activity Kind")).toBeNull();
  });

  it("offers the stacks of its period, and drops a stack the period leaves", async () => {
    const { user } = show();

    const stack = await screen.findByRole("combobox", { name: "Stack" });
    await user.click(stack);
    expect(
      (await screen.findAllByRole("option")).map((o) => o.textContent),
    ).toEqual([expect.stringContaining("Morning")]);
    await user.click(screen.getByRole("option", { name: /Morning/u }));
    expect(valueOf("stack")).toBe("4");

    await user.click(screen.getByRole("button", { name: "Weekly" }));

    expect(valueOf("stack")).toBe("");
    await user.click(stack);
    expect(
      (await screen.findAllByRole("option")).map((o) => o.textContent),
    ).toEqual([expect.stringContaining("Weekend")]);
  });

  it("starts at the name", async () => {
    show();

    expect(await screen.findByRole("textbox", { name: "Name" })).toHaveFocus();
  });

  it("keeps the period in view, and the rest under More fields", async () => {
    const { user } = show({ timePlan: { ref_id: "9" } as TimePlan });

    expect(await screen.findByRole("group", { name: "Period" })).toBeVisible();
    const more = screen.getByRole("button", { name: "More fields" });
    expect(more).toHaveAttribute("aria-expanded", "false");
    expect(
      screen.getByText(/⌘↵ creates and opens · In the time plan/u),
    ).toBeTruthy();
    // Closed, what they hold is still posted.
    expect(valueOf("eisen")).toBe("regular");

    await user.click(more);

    expect(
      screen.getByRole("button", { name: "Fewer fields" }),
    ).toHaveAttribute("aria-expanded", "true");
  });

  it("opens the rest when the WebAPI refused one of them, not one in view", async () => {
    const { unmount } = show(
      {},
      { actionResult: aFieldError("/period", "Nope") },
    );
    expect(
      await screen.findByRole("button", { name: "More fields" }),
    ).toBeTruthy();
    unmount();

    show({}, { actionResult: aFieldError("/start_at_date", "Nope") });

    expect(
      await screen.findByRole("button", { name: "Fewer fields" }),
    ).toBeTruthy();
  });

  it("asks what activity it is in the time plan it is made in", async () => {
    show({ timePlan: { ref_id: "5" as EntityId } as TimePlan });

    expect(await screen.findByText("Activity Kind")).toBeTruthy();
    expect(screen.getByText("Activity Feasability")).toBeTruthy();
  });

  it("asks for no aspect when the life plan is off", async () => {
    show({}, {}, [WorkspaceFeature.LIFE_PLAN]);

    await screen.findByText("New Chore");
    expect(valueOf("aspect")).toBeUndefined();
  });

  it("can't be changed with inputs off", async () => {
    show({}, { inputsEnabled: false });

    await screen.findByText("New Chore");
    expect(screen.getByRole("textbox", { name: "Name" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Weekly" })).toBeDisabled();
    // Under More fields, closed.
    expect(document.querySelector("input[name='mustDo']")).toBeDisabled();
    expect(screen.getByRole("button", { name: "Create" })).toBeDisabled();
  });
});
