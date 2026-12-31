import { describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { aChore, aChoreStack } from "@jupiter/core/apps/chores/testing/chore";
import { NamedEntityTag } from "@jupiter/webapi-client";

import { itIsAPublishedPage } from "~/testing/published-page";
import * as page from "~/routes/publish/chore-stack/$externalId";

const { loader } = page;

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const URL_PATH = "/publish/ext";
const PARAMS = { externalId: "ext" };

describe("the published page of a chore stack", () => {
  it("loads what was shared", async () => {
    apiClient.chores.choreStackLoadPublic.mockResolvedValue({
      aspect: { k: "aspect" },
      chapter: { k: "chapter" },
      chore_stack: {
        k: "chore_stack",
        name: "Shared",
        last_modified_time: "2026-06-15T09:00:00Z",
      },
      chores: { k: "chores" },
      contacts: { k: "contacts" },
      goal: { k: "goal" },
      location: { k: "location" },
      note: { k: "note" },
      tags: { k: "tags" },
    } as never);

    const result = await loader(loaderArgs(URL_PATH, PARAMS));

    expect(apiClient.chores.choreStackLoadPublic).toHaveBeenCalledWith({
      external_id: "ext",
    });
    expect(result).toMatchObject({
      aspect: { k: "aspect" },
      chapter: { k: "chapter" },
      choreStack: {
        k: "chore_stack",
        name: "Shared",
        last_modified_time: "2026-06-15T09:00:00Z",
      },
      chores: { k: "chores" },
      contacts: { k: "contacts" },
      goal: { k: "goal" },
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
    apiClient.chores.choreStackLoadPublic.mockResolvedValue({
      aspect: { k: "aspect" },
      chore_stack: {
        k: "chore_stack",
        name: "Shared",
        last_modified_time: "2026-06-15T09:00:00Z",
      },
      chores: { k: "chores" },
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
    apiClient.chores.choreStackLoadPublic.mockRejectedValue(makeApiError(404));

    await expect(loader(loaderArgs(URL_PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});

describe("the published page of a chore stack, shown", () => {
  itIsAPublishedPage(page, {
    path: "/publish/ext",
    pattern: "/publish/:externalId",
    entityType: NamedEntityTag.CHORE_STACK,
    loaderData: {
      choreStack: aChoreStack("1", "Mornings"),
      chores: [aChore("2", "Make the bed")],
      tags: [],
      contacts: [],
      location: null,
      note: null,
      aspect: null,
      chapter: null,
      goal: null,
    },
    shows: "Make the bed",
    notFound: "Could not find published chore stack ext!",
    error:
      "There was an error loading published chore stack ext! Please try again!",
  });
});
