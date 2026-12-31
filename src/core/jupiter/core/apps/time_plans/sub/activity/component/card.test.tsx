import type {
  ADate,
  EntityLink,
  HabitStack,
  TimePlanActivity,
  TimeEventInDayBlock,
} from "@jupiter/webapi-client";
import {
  BigPlanStatus,
  InboxTaskStatus,
  TimePlanActivityDoneness,
  WorkspaceFeature,
} from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import type { ComponentProps } from "react";
import { describe, expect, it, vi } from "vitest";

import {
  aBigPlan,
  someBigPlanStats,
} from "#/core/apps/big_plans/testing/big-plan";
import { aChore } from "#/core/apps/chores/testing/chore";
import { aHabit } from "#/core/apps/habits/testing/habit";
import { TimePlanActivityCard } from "#/core/apps/time_plans/sub/activity/component/card";
import { anActivity } from "#/core/apps/time_plans/testing/activity";
import { aTimePlan } from "#/core/apps/time_plans/testing/time-plan";
import { aTodoTask } from "#/core/apps/todo/testing/todo-task";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";
import { OnAPhone } from "#/core/testing/on-a-phone";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

type Props = ComponentProps<typeof TimePlanActivityCard>;

const PLAN = aTimePlan("9");
const TASK = anInboxTask("8", {
  name: "Call the bank" as never,
  status: InboxTaskStatus.IN_PROGRESS,
  due_date: "2026-06-18" as ADate,
});
const MEDITATE = aHabit("5", "Meditate");
const MEDITATE_TASKS = [
  anInboxTask("81", { owner: "Habit:std:5" as EntityLink }),
  anInboxTask("82", {
    owner: "Habit:std:5" as EntityLink,
    status: InboxTaskStatus.DONE,
  }),
];
const MOVE = aBigPlan("3", "Move house", { status: BigPlanStatus.IN_PROGRESS });

function at(refId: string, target: string, overrides = {}): TimePlanActivity {
  return anActivity(refId, target, { time_plan_ref_id: "9", ...overrides });
}

function show(
  activity: TimePlanActivity,
  overrides: Partial<Props> = {},
  closed: WorkspaceFeature[] = [],
) {
  const topLevelInfo = makeTopLevelInfo({ workspace: aWorkspace(closed) });
  return renderWithProviders(
    <TimePlanActivityCard
      topLevelInfo={topLevelInfo}
      activity={activity}
      timePlansByRefId={new Map([["9", PLAN]])}
      inboxTasksByRefId={
        new Map([TASK, ...MEDITATE_TASKS].map((task) => [task.ref_id, task]))
      }
      bigPlansByRefId={new Map([["3", MOVE]])}
      bigPlanStatsByRefId={new Map([["3", someBigPlanStats("3", 4, 1)]])}
      todoTasksByRefId={
        new Map([["4", aTodoTask("4", { name: "Buy milk" as never })]])
      }
      habitsByRefId={new Map([["5", MEDITATE]])}
      habitStacksByRefId={
        new Map([["15", { ref_id: "15", name: "Mornings" } as HabitStack]])
      }
      choresByRefId={new Map([["6", aChore("6", "Sweep the porch")]])}
      activityDoneness={{}}
      timeEventsByRefId={new Map()}
      fullInfo
      {...overrides}
    />,
    { topLevelInfo, path: "/app/workspace/apps/time-plans/9" },
  );
}

describe("TimePlanActivityCard", () => {
  it("links to an activity for a task, with how far along the task is", () => {
    show(at("21", "InboxTask:std:8"));

    const link = screen.getByRole("link", { name: /Call the bank/u });
    expect(link.getAttribute("href")).toBe(
      "/app/workspace/apps/time-plans/9/21",
    );
    expect(link.textContent).toContain("Must Do");
    expect(screen.getByTitle("Task").textContent).toBe("📥");
  });

  it("names a task gone from the plan", () => {
    show(at("21", "InboxTask:std:99"));

    expect(screen.getByRole("link", { name: /Archived Task/u })).toBeTruthy();
  });

  it("shows the time events of an activity, and leaves out the feasibility where it is grouped by it", () => {
    show(at("21", "InboxTask:std:8"), {
      showFeasability: false,
      timeEventsByRefId: new Map([
        ["tpa:21", [{ ref_id: "50" } as TimeEventInDayBlock]],
      ]),
    });

    const link = screen.getByRole("link", { name: /Call the bank/u });
    expect(link.textContent).toContain("📅");
    expect(link.textContent).not.toContain("Must Do");
  });

  it("can show the plan it is of instead of what it is for", () => {
    show(at("21", "InboxTask:std:8"), { showTimePlanName: true });

    expect(
      screen.getAllByText("Weekly plan for 2026 W25").length,
    ).toBeGreaterThan(0);
    expect(screen.queryByText("Call the bank")).toBeNull();
  });

  it.each([
    ["TodoTask:std:4", /Buy milk/u, "📝"],
    ["Chore:std:6", /Sweep the porch/u, "🧹"],
    ["HabitStack:std:15", /Mornings/u, "📚"],
  ])("links to an activity for %s", (target, name, icon) => {
    show(at("21", target));

    expect(screen.getByRole("link", { name }).getAttribute("href")).toBe(
      "/app/workspace/apps/time-plans/9/21",
    );
    expect(
      screen
        .getAllByText(icon)
        .some((chip) => chip.closest(".MuiChip-root") !== null),
    ).toBe(true);
  });

  it("shows how far along a big plan is", () => {
    show(at("21", "BigPlan:std:3"));

    const link = screen.getByRole("link", { name: /Move house/u });
    expect(link.textContent).toContain("[25%]");
    expect(link.textContent).toContain("🚧");
  });

  it("shows nothing of an app the workspace has off", () => {
    const { container } = show(at("21", "TodoTask:std:4"), {}, [
      WorkspaceFeature.TODO_TASK,
    ]);

    expect(screen.queryByText(/Buy milk/u)).toBeNull();
    expect(container.textContent).toBe("");
  });

  it("counts the tasks of a habit it stands for, and opens them up", async () => {
    const onToggleExpand = vi.fn();
    const { user } = show(at("21", "Habit:std:5"), {
      associatedInboxTaskActivities: [
        at("22", "InboxTask:std:81"),
        at("23", "InboxTask:std:82"),
      ],
      onToggleExpand,
      activityDoneness: { "21": TimePlanActivityDoneness.WORKING },
    });

    expect(
      screen.getByLabelText("1 not started, 1 done, 0 not done").textContent,
    ).toBe("1 not started · 1 done · 0 not done");
    expect(
      screen.getByRole("link", { name: "Meditate" }).getAttribute("href"),
    ).toBe("/app/workspace/apps/time-plans/9/21");
    await user.click(screen.getByTitle("Show tasks"));

    expect(onToggleExpand).toHaveBeenCalled();
  });

  it("counts the tasks with icons on a phone", () => {
    renderWithProviders(
      <OnAPhone>
        <TimePlanActivityCard
          topLevelInfo={makeTopLevelInfo()}
          activity={at("21", "Habit:std:5")}
          timePlansByRefId={new Map()}
          inboxTasksByRefId={
            new Map(MEDITATE_TASKS.map((task) => [task.ref_id, task]))
          }
          bigPlansByRefId={new Map()}
          todoTasksByRefId={new Map()}
          habitsByRefId={new Map([["5", MEDITATE]])}
          choresByRefId={new Map()}
          activityDoneness={{}}
          timeEventsByRefId={new Map()}
          fullInfo
          associatedInboxTaskActivities={[
            at("22", "InboxTask:std:81"),
            at("23", "InboxTask:std:82"),
          ]}
          expanded
        />
      </OnAPhone>,
    );

    expect(screen.getByText("📥1 ✅1 ⛔0")).toBeTruthy();
    expect(screen.getByTitle("Hide tasks")).toBeTruthy();
  });

  it("is picked by a click when it can be", async () => {
    const onClick = vi.fn();
    const { user } = show(at("21", "InboxTask:std:8"), {
      allowSelect: true,
      onClick,
    });

    await user.click(screen.getByText("Call the bank"));

    expect(onClick).toHaveBeenCalledWith(
      expect.objectContaining({ ref_id: "21" }),
    );
  });
});
