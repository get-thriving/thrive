import { InboxTaskStatus } from "@jupiter/webapi-client";
import { RouterProvider, createMemoryRouter } from "react-router";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { InboxTaskStack } from "#/core/common/sub/inbox_tasks/component/stack";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";
import { Providers, renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

function showAt(url: string, totalCnt: number) {
  const router = createMemoryRouter(
    [
      {
        path: "/tasks",
        Component: () => (
          <InboxTaskStack
            topLevelInfo={makeTopLevelInfo()}
            showOptions={{}}
            label="Today"
            inboxTasks={[anInboxTask("1")]}
            withPages={{
              retrieveOffsetParamName: "offset",
              totalCnt,
              pageSize: 10,
            }}
          />
        ),
      },
    ],
    { initialEntries: [url] },
  );
  render(
    <Providers>
      <RouterProvider router={router} />
    </Providers>,
  );
  return router;
}

function pages(): string[] {
  return Array.from(
    document.querySelector(".MuiToggleButtonGroup-root")!.children,
  ).map((page) => page.textContent ?? "");
}

describe("InboxTaskStack", () => {
  it("shows its tasks under its label, and hands on what is marked", async () => {
    const onCardMarkDone = vi.fn();
    const onCardMarkNotDone = vi.fn();
    const { user } = renderWithProviders(
      <InboxTaskStack
        topLevelInfo={makeTopLevelInfo()}
        showOptions={{ showHandleMarkDone: true, showHandleMarkNotDone: true }}
        label="Today"
        inboxTasks={[
          anInboxTask("1"),
          anInboxTask("2", { status: InboxTaskStatus.IN_PROGRESS }),
        ]}
        moreInfoByRefId={{}}
        onCardMarkDone={onCardMarkDone}
        onCardMarkNotDone={onCardMarkNotDone}
      />,
    );

    expect(await screen.findByText("Today")).toBeTruthy();
    expect(screen.getByText("Task 1")).toBeTruthy();
    expect(screen.getByText("Task 2")).toBeTruthy();
    await user.click(screen.getAllByRole("button", { name: "Mark done" })[1]);
    await vi.waitFor(() =>
      expect(onCardMarkDone.mock.calls[0][0].ref_id).toBe("2"),
    );
    await user.click(
      screen.getAllByRole("button", { name: "Mark not done" })[0],
    );
    await vi.waitFor(() =>
      expect(onCardMarkNotDone.mock.calls[0][0].ref_id).toBe("1"),
    );
  });

  it("shows nothing at all, label included, with no tasks", async () => {
    renderWithProviders(
      <>
        <p>page</p>
        <InboxTaskStack
          topLevelInfo={makeTopLevelInfo()}
          showOptions={{}}
          label="Today"
          inboxTasks={[]}
        />
      </>,
    );

    await screen.findByText("page");
    expect(screen.queryByText("Today")).toBeNull();
  });

  it("pages through the tasks, showing the pages near the one open", async () => {
    showAt("/tasks?offset=100&kind=chores", 200);

    await screen.findByText("Task 1");
    // Page 11 is open: the first, the last, and three on each side of it.
    expect(pages()).toEqual([
      "1",
      "...",
      "8",
      "9",
      "10",
      "11",
      "12",
      "13",
      "14",
      "...",
      "20",
    ]);
    expect(screen.getByRole("link", { name: "11" })).toHaveAttribute(
      "aria-pressed",
      "true",
    );
    // Each page keeps the rest of the query.
    expect(screen.getByRole("link", { name: "12" }).getAttribute("href")).toBe(
      "/tasks?offset=110&kind=chores",
    );
  });

  it("moves to the page picked", async () => {
    const router = showAt("/tasks", 25);
    const user = userEvent.setup();

    await screen.findByText("Task 1");
    expect(pages()).toEqual(["1", "2", "3"]);
    await user.click(screen.getByRole("link", { name: "3" }));

    expect(router.state.location.search).toBe("?offset=20");
    expect(screen.getByRole("link", { name: "3" })).toHaveAttribute(
      "aria-pressed",
      "true",
    );
  });
});
