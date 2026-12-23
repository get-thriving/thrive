// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";

import { loader } from "~/routes/publish/todo-task/$externalId";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const URL_PATH = "/publish/ext";
const PARAMS = { externalId: "ext" };

describe("the published page of a inbox task", () => {
  it("loads what was shared", async () => {
    apiClient.todo.todoTaskLoadPublic.mockResolvedValue({
      aspect: { k: "aspect" },
      chapter: { k: "chapter" },
      contacts: { k: "contacts" },
      goal: { k: "goal" },
      inbox_task: {
        k: "inbox_task",
        name: "Shared",
        last_modified_time: "2026-06-15T09:00:00Z",
      },
      location: { k: "location" },
      note: { k: "note" },
      tags: { k: "tags" },
      todo_task: { k: "todo_task" },
    } as never);

    const result = await loader(loaderArgs(URL_PATH, PARAMS));

    expect(apiClient.todo.todoTaskLoadPublic).toHaveBeenCalledWith({
      external_id: "ext",
    });
    expect(result).toMatchObject({
      aspect: { k: "aspect" },
      chapter: { k: "chapter" },
      contacts: { k: "contacts" },
      goal: { k: "goal" },
      inboxTask: {
        k: "inbox_task",
        name: "Shared",
        last_modified_time: "2026-06-15T09:00:00Z",
      },
      location: { k: "location" },
      note: { k: "note" },
      tags: { k: "tags" },
      todoTask: { k: "todo_task" },
    });
    expect(result?.pageMeta).toMatchObject({
      name: "Shared",
      canonicalUrl: expect.stringContaining(URL_PATH),
    });
  });

  it("fills in what the owner did not share", async () => {
    apiClient.todo.todoTaskLoadPublic.mockResolvedValue({
      aspect: { k: "aspect" },
      inbox_task: {
        k: "inbox_task",
        name: "Shared",
        last_modified_time: "2026-06-15T09:00:00Z",
      },
      todo_task: { k: "todo_task" },
    } as never);

    expect(await loader(loaderArgs(URL_PATH, PARAMS))).toMatchObject({
      chapter: null,
      contacts: [],
      goal: null,
      location: null,
      note: null,
      tags: [],
    });
  });

  it("is not found when nothing is shared there", async () => {
    apiClient.todo.todoTaskLoadPublic.mockRejectedValue(makeApiError(404));

    await expect(loader(loaderArgs(URL_PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});
