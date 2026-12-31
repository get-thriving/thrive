import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { WorkspaceFeature } from "@jupiter/webapi-client";

import { InboxTasksNoNothingCard } from "#/core/common/sub/inbox_tasks/component/no-nothing-card";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";
import { renderWithProviders } from "#/core/testing/render";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

describe("InboxTasksNoNothingCard", () => {
  it("offers to make a habit, a chore or a to-do", async () => {
    renderWithProviders(
      <InboxTasksNoNothingCard topLevelInfo={makeTopLevelInfo()} />,
    );

    expect(
      await screen.findByText(
        "There are no inbox tasks to show. You can create a new habit, chore, or inbox task.",
      ),
    ).toBeTruthy();
    expect(
      screen.getByRole("link", { name: "New Habit" }).getAttribute("href"),
    ).toBe("/app/workspace/apps/habits/habits/new");
    expect(
      screen.getByRole("link", { name: "New Chore" }).getAttribute("href"),
    ).toBe("/app/workspace/apps/chores/chores/new");
    expect(
      screen.getByRole("link", { name: "New Todo" }).getAttribute("href"),
    ).toBe("/app/workspace/apps/todos/new");
  });

  it("offers only what the workspace has", async () => {
    renderWithProviders(
      <>
        <InboxTasksNoNothingCard
          topLevelInfo={makeTopLevelInfo({
            workspace: aWorkspace([WorkspaceFeature.CHORES]),
          })}
        />
        <InboxTasksNoNothingCard
          topLevelInfo={makeTopLevelInfo({
            workspace: aWorkspace([WorkspaceFeature.HABITS]),
          })}
        />
        <InboxTasksNoNothingCard
          topLevelInfo={makeTopLevelInfo({
            workspace: aWorkspace([
              WorkspaceFeature.HABITS,
              WorkspaceFeature.CHORES,
              WorkspaceFeature.TODO_TASK,
            ]),
          })}
        />
      </>,
    );

    expect(
      await screen.findByText(/You can create a new habit or inbox task\./u),
    ).toBeTruthy();
    expect(
      screen.getByText(/You can create a new chore or inbox task\./u),
    ).toBeTruthy();
    expect(screen.getByText(/You can create a new inbox task\./u)).toBeTruthy();
  });
});
