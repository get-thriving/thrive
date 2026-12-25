import { describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { aHabit, aHabitStack } from "@jupiter/core/apps/habits/testing/habit";
import { NamedEntityTag } from "@jupiter/webapi-client";

import { itIsAPublishedPage } from "~/testing/published-page";
import * as page from "~/routes/publish/habit-stack/$externalId";

const { loader } = page;

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const URL_PATH = "/publish/ext";
const PARAMS = { externalId: "ext" };

describe("the published page of a habit stack", () => {
  it("loads what was shared", async () => {
    apiClient.habits.habitStackLoadPublic.mockResolvedValue({
      aspect: { k: "aspect" },
      chapter: { k: "chapter" },
      contacts: { k: "contacts" },
      goal: { k: "goal" },
      habit_stack: {
        k: "habit_stack",
        name: "Shared",
        last_modified_time: "2026-06-15T09:00:00Z",
      },
      habits: { k: "habits" },
      location: { k: "location" },
      note: { k: "note" },
      tags: { k: "tags" },
    } as never);

    const result = await loader(loaderArgs(URL_PATH, PARAMS));

    expect(apiClient.habits.habitStackLoadPublic).toHaveBeenCalledWith({
      external_id: "ext",
    });
    expect(result).toMatchObject({
      aspect: { k: "aspect" },
      chapter: { k: "chapter" },
      contacts: { k: "contacts" },
      goal: { k: "goal" },
      habitStack: {
        k: "habit_stack",
        name: "Shared",
        last_modified_time: "2026-06-15T09:00:00Z",
      },
      habits: { k: "habits" },
      location: { k: "location" },
      note: { k: "note" },
      tags: { k: "tags" },
    });
    expect(result?.pageMeta).toMatchObject({
      name: "Shared",
      canonicalUrl: expect.stringContaining(URL_PATH),
    });
  });

  it("fills in what the owner did not share", async () => {
    apiClient.habits.habitStackLoadPublic.mockResolvedValue({
      aspect: { k: "aspect" },
      habit_stack: {
        k: "habit_stack",
        name: "Shared",
        last_modified_time: "2026-06-15T09:00:00Z",
      },
      habits: { k: "habits" },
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
    apiClient.habits.habitStackLoadPublic.mockRejectedValue(makeApiError(404));

    await expect(loader(loaderArgs(URL_PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});

describe("the published page of a habit stack, shown", () => {
  itIsAPublishedPage(page, {
    path: "/publish/ext",
    pattern: "/publish/:externalId",
    entityType: NamedEntityTag.HABIT_STACK,
    loaderData: {
      habitStack: aHabitStack("1", "Mornings"),
      habits: [aHabit("2", "Stretch")],
      tags: [],
      contacts: [],
      location: null,
      note: null,
      aspect: null,
      chapter: null,
      goal: null,
    },
    shows: "Stretch",
    notFound: "Could not find published habit stack ext!",
    error:
      "There was an error loading published habit stack ext! Please try again!",
  });
});
