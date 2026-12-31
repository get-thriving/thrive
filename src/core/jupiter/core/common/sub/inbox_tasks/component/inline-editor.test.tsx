import type {
  ADate,
  EntityLink,
  InboxTaskLoadResult,
} from "@jupiter/webapi-client";
import {
  Difficulty,
  InboxTaskStatus,
  WorkspaceFeature,
} from "@jupiter/webapi-client";
import { screen, within } from "@testing-library/react";
import type { ComponentProps } from "react";
import { describe, expect, it } from "vitest";

import { aBigPlan } from "#/core/apps/big_plans/testing/big-plan";
import { InboxTaskInlineEditor } from "#/core/common/sub/inbox_tasks/component/inline-editor";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";
import { renderWithProviders } from "#/core/testing/render";
import { recordPosts } from "#/core/testing/route-page";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

type Props = ComponentProps<typeof InboxTaskInlineEditor>;

const PATH = "/app/workspace/core/inbox-tasks/7";

const TASK = anInboxTask("7", {
  name: "Call mom" as never,
  actionable_date: "2026-06-01" as ADate,
  due_date: "2026-06-04" as ADate,
});

function show(overrides: Partial<Props> = {}) {
  const posts = recordPosts({ theType: "no-error-some-data", data: {} });
  const inboxTask = overrides.inboxTask ?? TASK;
  const rendered = renderWithProviders(
    <InboxTaskInlineEditor
      action={PATH}
      topLevelInfo={makeTopLevelInfo()}
      inputsEnabled={true}
      inboxTask={inboxTask}
      inboxTaskInfo={{ inbox_task: inboxTask } as InboxTaskLoadResult}
      {...overrides}
    />,
    { path: PATH, action: posts.action },
  );
  return { ...rendered, posts };
}

function row(id: string): HTMLElement {
  return document.querySelector<HTMLElement>(`[data-inline-row='${id}']`)!;
}

describe("InboxTaskInlineEditor", () => {
  it("shows the task, with no Save", async () => {
    show();

    expect(await screen.findByRole("textbox", { name: "Name" })).toHaveValue(
      "Call mom",
    );
    expect(
      [...document.querySelectorAll("[data-inline-row]")].map((r) =>
        r.getAttribute("data-inline-row"),
      ),
    ).toEqual(["name", "key", "status", "eisen", "difficulty", "dates"]);
    expect(
      within(row("status")).getByText("Status · Not Started"),
    ).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
  });

  it("saves the name on Enter, as its row alone", async () => {
    const { user, posts } = show();

    const name = await screen.findByRole("textbox", { name: "Name" });
    await user.clear(name);
    await user.type(name, "Call dad{Enter}");

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "name", name: "Call dad" });
    expect(posts.all).toHaveLength(1);
  });

  it("holds an empty name", async () => {
    const { user, posts } = show();

    await user.clear(await screen.findByRole("textbox", { name: "Name" }));
    await user.keyboard("{Enter}");

    await expect
      .poll(() => row("name").getAttribute("data-inline-state"))
      .toBe("held");
    expect(posts.all).toHaveLength(0);
  });

  it("marks it done, then offers to reactivate it", async () => {
    const { user, posts } = show();

    await user.click(
      within(row("status")).getByRole("button", { name: "Mark Done" }),
    );

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "status", status: InboxTaskStatus.DONE });
    expect(
      within(row("status")).getByRole("button", { name: "Reactivate" }),
    ).toBeTruthy();
  });

  it("saves a difficulty picked", async () => {
    const { user, posts } = show();

    await user.click(document.getElementById("difficulty-hard")!);

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "row",
        row: "difficulty",
        difficulty: Difficulty.HARD,
      });
  });

  it("puts it off by a week, keeping the days between its dates", async () => {
    const { user, posts } = show();

    await user.click(within(row("dates")).getByRole("button", { name: "+1w" }));

    await expect.poll(() => posts.last()?.row).toBe("dates");
    const { actionableDate, dueDate } = posts.last()!;
    expect(
      (Date.parse(dueDate as string) - Date.parse(actionableDate as string)) /
        86_400_000,
    ).toBe(3);
  });

  it("changes only the status of a task its generator owns", async () => {
    show({
      inboxTask: anInboxTask("7", { owner: "Habit:std:3" as EntityLink }),
    });

    expect(await screen.findByRole("textbox", { name: "Name" })).toBeDisabled();
    expect(
      within(row("dates")).getByRole("button", { name: "+1d" }),
    ).toBeDisabled();
    expect(
      within(row("status")).getByRole("button", { name: "Mark Done" }),
    ).toBeEnabled();
  });

  it("names the big plan of a big plan's task, when big plans are on", async () => {
    const task = anInboxTask("7", { owner: "BigPlan:std:3" as EntityLink });
    const info = {
      inbox_task: task,
      big_plan: aBigPlan("3", "Marathon"),
    } as InboxTaskLoadResult;

    const { unmount } = show({ inboxTask: task, inboxTaskInfo: info });
    expect(await screen.findByDisplayValue("Marathon")).toBeTruthy();
    unmount();

    show({
      inboxTask: task,
      inboxTaskInfo: info,
      topLevelInfo: makeTopLevelInfo({
        workspace: aWorkspace([WorkspaceFeature.BIG_PLANS]),
      }),
    });
    await screen.findByRole("textbox", { name: "Name" });
    expect(screen.queryByDisplayValue("Marathon")).toBeNull();
  });

  it("changes nothing for someone who may only read it", async () => {
    show({ inputsEnabled: false });

    expect(await screen.findByRole("textbox", { name: "Name" })).toBeDisabled();
    expect(
      within(row("status")).getByRole("button", { name: "Mark Done" }),
    ).toBeDisabled();
  });
});
