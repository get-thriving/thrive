import type { EntityId } from "@jupiter/webapi-client";
import { RecurringTaskPeriod, WorkspaceFeature } from "@jupiter/webapi-client";
import { screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { aGoal, anAspect } from "#/core/apps/life_plan/testing/life-plan";
import { TODO_TASK } from "#/core/common/sub/inbox_tasks/parent-link-namespace";
import { aScoreOverview } from "#/core/gamification/testing/score";
import { ShowReport } from "#/core/report/component/show-report";
import {
  aRecurringSummary,
  aReport,
  aWorkableSummary,
  anInboxTasksSummary,
  named,
} from "#/core/report/testing/report";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

const ASPECTS = [
  anAspect("1", "Life", null, ["2"]),
  anAspect("2", "Health", "1"),
];
const GOALS = [
  aGoal("11", "Get fit", "2"),
  aGoal("10", "Run a marathon", "2", "11"),
];

const REPORT = aReport({
  global_inbox_tasks_summary: anInboxTasksSummary(TODO_TASK, [5, 1, 1, 1, 2]),
  global_big_plans_summary: aWorkableSummary(
    [2, 0, 1, 0, 1],
    [["3", "Move house"]],
  ),
  per_period_breakdown: [
    {
      name: named("Daily"),
      inbox_tasks_summary: anInboxTasksSummary(TODO_TASK, [1, 0, 0, 0, 1]),
      big_plans_summary: aWorkableSummary(),
    },
  ],
  per_aspect_breakdown: [
    {
      ref_id: "2" as EntityId,
      name: named("Health"),
      big_plans_summary: aWorkableSummary([1, 0, 0, 0, 1]),
    },
  ],
  per_goal_breakdown: [
    {
      ref_id: "10" as EntityId,
      name: named("Run a marathon"),
      big_plans_summary: aWorkableSummary([1, 0, 1, 0, 0]),
    },
  ],
  per_habit_breakdown: [
    {
      ref_id: "5" as EntityId,
      name: named("Run"),
      archived: false,
      suspended: false,
      period: RecurringTaskPeriod.DAILY,
      summary: aRecurringSummary(4, 1),
    },
  ],
  per_chore_breakdown: [
    {
      ref_id: "6" as EntityId,
      name: named("Sweep the porch"),
      archived: false,
      suspended: false,
      period: RecurringTaskPeriod.WEEKLY,
      summary: aRecurringSummary(1, 0),
    },
  ],
  per_big_plan_breakdown: [
    {
      ref_id: "3" as EntityId,
      name: named("Move house"),
      summary: {
        created_cnt: 4,
        not_started_cnt: 0,
        working_cnt: 0,
        not_done_cnt: 1,
        not_done_ratio: 0.25,
        done_cnt: 3,
        done_ratio: 0.75,
      },
    },
  ],
  user_score_overview: aScoreOverview(),
});

function show(closed: WorkspaceFeature[] = []) {
  const topLevelInfo = makeTopLevelInfo({ workspace: aWorkspace(closed) });
  return renderWithProviders(
    <ShowReport
      topLevelInfo={topLevelInfo}
      allAspects={ASPECTS}
      allGoals={GOALS}
      report={REPORT}
    />,
    { topLevelInfo },
  );
}

function panel(): ReturnType<typeof within> {
  return within(
    screen.getAllByRole("tabpanel").find((p) => !p.hidden) as HTMLElement,
  );
}

describe("ShowReport", () => {
  it("sums up the period's tasks and big plans, with the user's scores", () => {
    show();

    expect(screen.getByText(/🚀 Weekly as of 2026-06-15/u)).toBeTruthy();
    expect(screen.getByText("💪 Score")).toBeTruthy();
    const rows = (panel().getAllByRole("row") as HTMLTableRowElement[]).map(
      (row) => [...row.cells].map((cell) => cell.textContent),
    );
    expect(rows[1]).toEqual(["Total", "5", "1", "1", "1", "2"]);
    expect(rows).toContainEqual(["To-do", "5", "1", "1", "1", "2"]);
    // Every source the report counts has its row, so the rows add up.
    expect(rows.map((row) => row[0])).toEqual(
      expect.arrayContaining(["Working Mem Cleanup", "Time Plan", "Journal"]),
    );
    expect(panel().getByText("📥 Created: 2")).toBeTruthy();
    expect(
      panel().getByRole("link", { name: "Move house" }).getAttribute("href"),
    ).toBe("/app/workspace/apps/big-plans/3");
  });

  it("breaks the period down by its periods, aspects and goals", async () => {
    const { user } = show();

    await user.click(screen.getByRole("tab", { name: "⌛ By Periods" }));
    expect(panel().getByText("Daily")).toBeTruthy();

    await user.click(screen.getByRole("tab", { name: "💡 By Aspects" }));
    expect(panel().getByText("Life / Health")).toBeTruthy();

    await user.click(screen.getByRole("tab", { name: "🎯 By Goals" }));
    expect(panel().getByText("Get fit / Run a marathon")).toBeTruthy();
  });

  it("lists the habits, chores and big plans worked on", async () => {
    const { user } = show();

    await user.click(screen.getByRole("tab", { name: "💪 By Habits" }));
    expect(
      panel().getByRole("link", { name: "Run" }).getAttribute("href"),
    ).toBe("/app/workspace/apps/habits/habits/5");

    await user.click(screen.getByRole("tab", { name: "♻️ By Chore" }));
    expect(panel().getByRole("link", { name: "Sweep the porch" })).toBeTruthy();

    await user.click(screen.getByRole("tab", { name: "🌍 By Big Plan" }));
    expect(panel().getByRole("link", { name: "Move house" })).toBeTruthy();
  });

  it("opens the panel of the tab picked when the life plan is off", async () => {
    const { user } = show([WorkspaceFeature.LIFE_PLAN]);

    expect(screen.queryByRole("tab", { name: "💡 By Aspects" })).toBeNull();
    await user.click(screen.getByRole("tab", { name: "💪 By Habits" }));
    expect(panel().getByRole("link", { name: "Run" })).toBeTruthy();

    await user.click(screen.getByRole("tab", { name: "♻️ By Chore" }));
    expect(panel().getByRole("link", { name: "Sweep the porch" })).toBeTruthy();
  });

  it("opens the panel of the tab picked when habits and chores are off", async () => {
    const { user } = show([WorkspaceFeature.HABITS, WorkspaceFeature.CHORES]);

    await user.click(screen.getByRole("tab", { name: "🌍 By Big Plan" }));

    expect(panel().getByRole("link", { name: "Move house" })).toBeTruthy();
  });
});
