import {
  type ADate,
  type BigPlan,
  Difficulty,
  Eisen,
  type EntityLink,
  type HabitStack,
  type InboxTask,
  type InboxTaskLoadResult,
  InboxTaskStatus,
  WorkspaceFeature,
} from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import type { ComponentProps } from "react";
import { describe, expect, it } from "vitest";

import { InboxTaskPropertiesEditor } from "#/core/common/sub/inbox_tasks/component/properties-editor";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";
import { aFieldError } from "#/core/infra/action-result";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

function input(name: string): HTMLInputElement {
  return document.querySelector<HTMLInputElement>(`input[name='${name}']`)!;
}

// What the form sends for a field the user may not change.
function sentInstead(name: string): string | undefined {
  return document.querySelector<HTMLInputElement>(
    `input[type='hidden'][name='${name}']`,
  )?.value;
}

function intents(): string[] {
  return Array.from(
    document.querySelectorAll<HTMLButtonElement>("button[name='intent']"),
  )
    .filter((button) => button.textContent !== "Save")
    .map((button) => `${button.textContent}=${button.value}`);
}

function show(
  inboxTask: InboxTask,
  extra: Partial<ComponentProps<typeof InboxTaskPropertiesEditor>> = {},
  info: Partial<InboxTaskLoadResult> = {},
) {
  return renderWithProviders(
    <InboxTaskPropertiesEditor
      title="Properties"
      topLevelInfo={makeTopLevelInfo()}
      inputsEnabled
      inboxTask={inboxTask}
      inboxTaskInfo={{ inbox_task: inboxTask, ...info } as InboxTaskLoadResult}
      {...extra}
    />,
  );
}

describe("InboxTaskPropertiesEditor", () => {
  it("edits all of a to-do's task, and offers what fits its status", async () => {
    show(
      anInboxTask("1", {
        name: "Call mom" as never,
        eisen: Eisen.URGENT,
        difficulty: Difficulty.MEDIUM,
        due_date: "2026-06-20" as ADate,
      }),
      { actionData: aFieldError("/name", "Too short") },
      { todo_task: { ref_id: "1" } as never },
    );

    expect(await screen.findByText("Properties")).toBeTruthy();
    expect(screen.getByText("Too short")).toBeTruthy();
    expect(input("name").value).toBe("Call mom");
    expect(input("name").readOnly).toBe(false);
    expect(input("refId").value).toBe("1");
    expect(input("namespace").value).toBe("TodoTask:std");
    expect(input("status").value).toBe(InboxTaskStatus.NOT_STARTED);
    expect(input("eisen").value).toBe(Eisen.URGENT);
    expect(input("difficulty").value).toBe(Difficulty.MEDIUM);
    expect(input("dueDate").value).toBe("2026-06-20");
    expect(
      screen.getByText(/Due At \[Optional\]/u, { selector: "label" }),
    ).toBeTruthy();
    expect(
      screen.getByRole("link", { name: "Todo Task" }).getAttribute("href"),
    ).toBe("/app/workspace/apps/todos/1");
    expect(intents()).toEqual([
      "Mark Done=mark-done",
      "Mark Not Done=mark-not-done",
      "Start=start",
      "Block=block",
      "Delay by 1 Day=delay-1-day",
      "Delay by 1 Week=delay-1-week",
      "Delay by 1 Month=delay-1-month",
    ]);
    expect(screen.getByRole("button", { name: "Save" })).toHaveAttribute(
      "value",
      "update",
    );
  });

  it.each([
    [
      InboxTaskStatus.IN_PROGRESS,
      ["mark-done", "mark-not-done", "block", "stop"],
    ],
    [
      InboxTaskStatus.BLOCKED,
      ["mark-done", "mark-not-done", "restart", "stop"],
    ],
    [InboxTaskStatus.DONE, ["reactivate"]],
    [InboxTaskStatus.NOT_DONE, ["reactivate"]],
  ])("offers what a task that is %s can become", async (status, expected) => {
    show(
      anInboxTask("1", { owner: "Habit:std:9" as EntityLink, status }),
      {},
      { habit: { ref_id: "9" } as never },
    );

    await screen.findByText("Properties");
    expect(intents().map((intent) => intent.split("=")[1])).toEqual(expected);
  });

  it("keeps what a habit says about its task", async () => {
    show(
      anInboxTask("1", { owner: "Habit:std:9" as EntityLink }),
      {},
      {
        habit: { ref_id: "9" } as never,
        habit_stack: { name: "Mornings" } as HabitStack,
      },
    );

    await screen.findByText("Properties");
    expect(input("name").readOnly).toBe(true);
    expect(input("name").disabled).toBe(true);
    expect(sentInstead("name")).toBe("Task 1");
    expect(screen.getByRole("button", { name: "Urgent" })).toBeDisabled();
    expect(
      screen.queryByText(/\[Optional\]/u, { selector: "label" }),
    ).toBeNull();
    expect(screen.queryByRole("button", { name: "Delay by 1 Day" })).toBeNull();
    expect(screen.getByText("Mornings")).toBeTruthy();
    expect(
      screen.getByRole("link", { name: "Habit" }).getAttribute("href"),
    ).toBe("/app/workspace/apps/habits/habits/9");
  });

  it("names the big plan of a big plan's task, when big plans are on", async () => {
    const task = anInboxTask("1", { owner: "BigPlan:std:5" as EntityLink });
    const info = {
      big_plan: { ref_id: "5", name: "Move house" } as BigPlan,
    };
    const { unmount } = show(task, {}, info);

    expect(await screen.findByDisplayValue("Move house")).toBeTruthy();
    unmount();

    show(
      task,
      {
        topLevelInfo: makeTopLevelInfo({
          workspace: aWorkspace([WorkspaceFeature.BIG_PLANS]),
        }),
      },
      info,
    );
    await screen.findByText("Properties");
    expect(screen.queryByDisplayValue("Move house")).toBeNull();
  });

  it("puts its names and intents under a prefix, and links to the task", async () => {
    show(anInboxTask("1"), {
      showLinkToInboxTask: true,
      intentPrefix: "inbox-task",
      namePrefix: "inboxTask",
      fieldsPrefix: "inbox_task",
      actionData: aFieldError("/inbox_task_name", "Too long"),
    });

    expect(await screen.findByText("Too long")).toBeTruthy();
    expect(input("inboxTaskName").value).toBe("Task 1");
    expect(input("inboxTaskRefId").value).toBe("1");
    expect(intents()[0]).toBe("Mark Done=inbox-task-mark-done");
    expect(screen.getByRole("button", { name: "Save" })).toHaveAttribute(
      "value",
      "inbox-task-update",
    );
    expect(
      screen.getByRole("link", { name: /Inbox Task/u }).getAttribute("href"),
    ).toBe("/app/workspace/core/inbox-tasks/1");
  });

  it("locks everything when inputs are off", async () => {
    show(anInboxTask("1"), { inputsEnabled: false });

    await screen.findByText("Properties");
    expect(screen.getByRole("button", { name: "Mark Done" })).toBeDisabled();
    expect(input("name").readOnly).toBe(true);
    expect(input("name").disabled).toBe(true);
  });

  it("sends the name the user types when it is theirs to change", async () => {
    show(anInboxTask("1"));

    await screen.findByText("Properties");
    expect(input("name").disabled).toBe(false);
    expect(sentInstead("name")).toBeUndefined();
  });
});
