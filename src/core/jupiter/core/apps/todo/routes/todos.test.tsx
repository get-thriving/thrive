import { screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import type {
  ADate,
  Contact,
  EntityLink,
  InboxTask,
  Timestamp,
  TodoTaskFindResultEntry,
  UserLight,
} from "@jupiter/webapi-client";
import { InboxTaskStatus } from "@jupiter/webapi-client";

import { aTodoTask } from "#/core/apps/todo/testing/todo-task";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";
import * as page from "#/core/apps/todo/routes/todos";
import { makeApiError } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/todos";

afterEach(() => {
  vi.useRealTimers();
});

describe("the todos page", () => {
  it("loads the open todos, and those archived in the board's window", async () => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(new Date("2026-06-15T10:00:00Z"));
    apiClient.todo.todoTaskFind
      .mockResolvedValueOnce({
        entries: [{ todo_task: { ref_id: "1", archived: false } }],
      } as never)
      .mockResolvedValueOnce({
        entries: [
          { todo_task: { ref_id: "2", archived: true } },
          { todo_task: { ref_id: "3", archived: false } },
        ],
      } as never);
    apiClient.contacts.contactFind.mockResolvedValue({
      contacts: [{ ref_id: "8" }],
    } as never);

    const data = await page.loader(loaderArgs(PATH));

    expect(apiClient.todo.todoTaskFind).toHaveBeenNthCalledWith(
      1,
      expect.objectContaining({ allow_archived: false }),
    );
    expect(apiClient.todo.todoTaskFind).toHaveBeenNthCalledWith(
      2,
      expect.objectContaining({
        allow_archived: true,
        filter_finished_after: "2026-06-07T10:00:00.000Z",
      }),
    );
    expect(data).toEqual({
      entries: [{ todo_task: { ref_id: "1", archived: false } }],
      archivedEntries: [{ todo_task: { ref_id: "2", archived: true } }],
      allContacts: [{ ref_id: "8" }],
    });
  });

  it("fails when the WebAPI fails", async () => {
    apiClient.todo.todoTaskFind.mockRejectedValue(makeApiError(500));
    apiClient.contacts.contactFind.mockResolvedValue({
      contacts: [],
    } as never);

    await expect(page.loader(loaderArgs(PATH))).rejects.toBeTruthy();
  });
});

describe("the todos page, shown", () => {
  const GRACE = { ref_id: "c", name: "Grace" } as Contact;
  const ADA = { ref_id: "1", name: "Ada" } as UserLight;

  function anEntry(
    refId: string,
    task: Partial<InboxTask> | null,
    rest: Partial<TodoTaskFindResultEntry> = {},
  ): TodoTaskFindResultEntry {
    return {
      todo_task: aTodoTask(refId),
      owner: ADA,
      inbox_task:
        task === null
          ? null
          : anInboxTask(refId, {
              owner: `TodoTask:std:${refId}` as EntityLink,
              ...task,
            }),
      ...rest,
    } as TodoTaskFindResultEntry;
  }

  const ENTRIES = [
    anEntry("1", { due_date: "2026-06-15" as ADate }),
    anEntry("2", { due_date: "2026-06-18" as ADate }, { contacts: [GRACE] }),
    anEntry("3", { due_date: "2026-06-28" as ADate }),
    anEntry("4", {}),
  ];

  function show(
    options: { path?: string; phone?: boolean; entries?: object[] } = {},
  ) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: options.path ?? PATH,
      pattern: PATH,
      phone: options.phone,
      loaderData: {
        entries: options.entries ?? ENTRIES,
        archivedEntries: [
          anEntry(
            "5",
            {
              status: InboxTaskStatus.DONE,
              archived: true,
              completed_time: "2026-06-14T09:00:00Z" as Timestamp,
            },
            { todo_task: aTodoTask("5", { archived: true }) },
          ),
        ],
        allContacts: [GRACE],
      },
      routes: [
        {
          path: "/app/workspace/core/inbox-tasks/update-status-and-eisen",
          action: posts.action,
        },
      ],
    });
    return { ...rendered, posts };
  }

  it("puts the tasks in buckets by when they are due, and marks one done", async () => {
    const { user, posts } = show();

    expect(await screen.findByText("Due today")).toBeTruthy();
    for (const bucket of ["Due this week", "Due this month", "Due later"]) {
      expect(screen.getByText(bucket)).toBeTruthy();
    }
    expect(
      screen.getByRole("link", { name: /Task 1/u }).getAttribute("href"),
    ).toBe("/app/workspace/apps/todos/1");
    await user.click(screen.getAllByRole("button", { name: "Mark done" })[0]);

    await expect
      .poll(() => posts.last())
      .toMatchObject({ id: "1", status: InboxTaskStatus.DONE });
  });

  it("says a bucket is empty, and offers a todo due then", async () => {
    show({ entries: [ENTRIES[0]] });

    expect(await screen.findByText("Due today")).toBeTruthy();
    expect(
      screen
        .getAllByRole("link", { name: /New/u })
        .map((link) => link.getAttribute("href")),
    ).toContain("/app/workspace/apps/todos/new?initialDueDate=week");
  });

  it("opens a phone on the first bucket with something in it", async () => {
    show({ phone: true, entries: [ENTRIES[3]] });

    expect(
      await screen.findByRole("tab", { name: "Due later", selected: true }),
    ).toBeTruthy();
    expect(screen.getByRole("link", { name: /Task 4/u })).toBeTruthy();
  });

  it("lists the todos by name, with their tags, and marks one done", async () => {
    const { user, posts } = show({
      path: `${PATH}?todos[view]=list`,
      entries: [ENTRIES[1], ENTRIES[0], anEntry("6", null)],
    });

    const links = await screen.findAllByRole("link", { name: /Todo \d/u });
    expect(
      links.map((link) => link.getAttribute("href")?.split("?")[0]),
    ).toEqual([
      "/app/workspace/apps/todos/1",
      "/app/workspace/apps/todos/2",
      "/app/workspace/apps/todos/6",
    ]);
    expect(screen.getByText(/Grace/u)).toBeTruthy();
    expect(screen.getAllByRole("button", { name: "Mark done" })).toHaveLength(
      2,
    );
    await user.click(screen.getAllByRole("button", { name: "Mark done" })[1]);

    await expect
      .poll(() => posts.last())
      .toMatchObject({ id: "2", status: InboxTaskStatus.DONE });
  });

  it("shows only the todos with the contacts picked", async () => {
    show({ path: `${PATH}?todos[view]=list&todos[contacts]=c` });

    expect(await screen.findByRole("link", { name: /Todo 2/u })).toBeTruthy();
    expect(screen.queryByRole("link", { name: /Todo 1/u })).toBeNull();
  });

  it.each([
    ["kanban", false],
    ["kanban", true],
    ["kanban-by-eisen", false],
    ["kanban-by-eisen", true],
    ["board", false],
  ])("shows the tasks in the %s view (on a phone: %s)", async (view, phone) => {
    show({ path: `${PATH}?todos[view]=${view}`, phone });

    expect(
      (await screen.findAllByRole("link", { name: /Task/u })).length,
    ).toBeGreaterThan(0);
  });

  it("says to make one when there are none", async () => {
    show({ entries: [] });

    expect(
      await screen.findByText(
        "There are no todo tasks to show. You can create a new task.",
      ),
    ).toBeTruthy();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error loading the todo tasks! Please try again!",
  });
});
