// @vitest-environment node
import { afterEach, describe, expect, it, vi } from "vitest";

import { loader } from "#/core/apps/todo/routes/todos";
import { makeApiError } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";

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

    const data = await loader(loaderArgs(PATH));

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

    await expect(loader(loaderArgs(PATH))).rejects.toBeTruthy();
  });
});
