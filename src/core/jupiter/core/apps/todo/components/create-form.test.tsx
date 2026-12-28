import type {
  ADate,
  AspectSummary,
  EntityId,
  TimePlan,
} from "@jupiter/webapi-client";
import { WorkspaceFeature } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { aLifePlan, anAspect } from "#/core/apps/life_plan/testing/life-plan";
import type { TodoTaskCreateFormData } from "#/core/apps/todo/components/create-form";
import { TodoTaskCreateForm } from "#/core/apps/todo/components/create-form";
import { aFieldError } from "#/core/infra/action-result";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

const ROOT = anAspect("1", "Life", null) as AspectSummary;

function show(
  data: Partial<TodoTaskCreateFormData> = {},
  closed: WorkspaceFeature[] = [],
) {
  const topLevelInfo = makeTopLevelInfo({ workspace: aWorkspace(closed) });
  return renderWithProviders(
    <TodoTaskCreateForm
      topLevelInfo={topLevelInfo}
      inputsEnabled={true}
      actionResult={undefined}
      rootAspect={ROOT}
      lifePlan={aLifePlan()}
      allAspects={[ROOT, anAspect("2", "Health", "1") as AspectSummary]}
      allChapters={[]}
      allGoals={[]}
      allMilestones={[]}
      timePlan={null}
      {...data}
    />,
    { topLevelInfo },
  );
}

function valueOf(name: string): string | undefined {
  return document.querySelector<HTMLInputElement>(`input[name='${name}']`)
    ?.value;
}

describe("TodoTaskCreateForm", () => {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(new Date("2026-06-15T09:00:00Z"));
  });
  afterEach(() => {
    vi.useRealTimers();
  });

  it("starts a plain todo under the root aspect, due whenever", async () => {
    show();

    expect(await screen.findByText("New Todo Task")).toBeTruthy();
    expect(valueOf("name")).toBe("");
    expect(valueOf("aspect")).toBe("1");
    expect(valueOf("dueDate")).toBe("");
    expect(valueOf("actionableDate")).toBe("");
    expect(screen.queryByText("Time Plan Activity Kind")).toBeNull();
    expect(
      screen.getByRole("button", { name: "Create" }).getAttribute("value"),
    ).toBe("create");
    expect(
      screen
        .getByRole("button", { name: "Create & Another" })
        .getAttribute("value"),
    ).toBeTruthy();
  });

  it.each([
    ["day", "2026-06-15"],
    ["week", "2026-06-21"],
    ["month", "2026-06-30"],
    ["year", "2026-12-31"],
  ] as const)(
    "is due at the end of the %s it is made for",
    async (period, date) => {
      show({ initialDueDate: period });

      await screen.findByText("New Todo Task");
      expect(valueOf("dueDate")).toBe(date);
    },
  );

  it("runs over the time plan it is made in, as one of its activities", async () => {
    show({
      timePlan: {
        ref_id: "5" as EntityId,
        start_date: "2026-06-15" as ADate,
        end_date: "2026-06-21" as ADate,
      } as TimePlan,
    });

    await screen.findByText("New Todo Task");
    expect(valueOf("actionableDate")).toBe("2026-06-15");
    expect(valueOf("dueDate")).toBe("2026-06-21");
    expect(screen.getByText("Time Plan Activity Kind")).toBeTruthy();
    expect(screen.getByText("Time Plan Activity Feasability")).toBeTruthy();
  });

  it("asks for no aspect when the life plan is off", async () => {
    show({}, [WorkspaceFeature.LIFE_PLAN]);

    await screen.findByText("New Todo Task");
    expect(valueOf("aspect")).toBeUndefined();
  });

  it("keeps the rest under More fields, saying what it is set to", async () => {
    const { user } = show({ initialDueDate: "week" });

    const more = await screen.findByRole("button", { name: "More fields" });
    expect(more).toHaveAttribute("aria-expanded", "false");
    expect(screen.getByText(/Due 2026-06-21/u)).toBeTruthy();
    // Closed, what they hold is still posted.
    expect(valueOf("eisen")).toBe("regular");

    await user.click(more);

    expect(
      screen.getByRole("button", { name: "Fewer fields" }),
    ).toHaveAttribute("aria-expanded", "true");
  });

  it("opens the rest when the WebAPI refused one of them", async () => {
    renderWithProviders(
      <TodoTaskCreateForm
        topLevelInfo={makeTopLevelInfo()}
        inputsEnabled={true}
        actionResult={aFieldError("/due_date", "Too late")}
        rootAspect={ROOT}
        lifePlan={aLifePlan()}
        allAspects={[ROOT]}
        allChapters={[]}
        allGoals={[]}
        allMilestones={[]}
        timePlan={null}
      />,
    );

    expect(
      await screen.findByRole("button", { name: "Fewer fields" }),
    ).toBeTruthy();
    expect(screen.getByText("Too late")).toBeTruthy();
  });
});
