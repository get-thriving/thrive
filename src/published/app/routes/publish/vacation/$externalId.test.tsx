import { describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { aVacation } from "@jupiter/core/apps/vacations/testing/vacation";
import { aNote } from "@jupiter/core/common/sub/notes/testing/note";
import { NamedEntityTag } from "@jupiter/webapi-client";

import { itIsAPublishedPage } from "~/testing/published-page";
import * as page from "~/routes/publish/vacation/$externalId";

const { loader } = page;

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const URL_PATH = "/publish/ext";
const PARAMS = { externalId: "ext" };

describe("the published page of a vacation", () => {
  it("loads what was shared", async () => {
    apiClient.vacations.vacationLoadPublic.mockResolvedValue({
      contacts: { k: "contacts" },
      locations: { k: "locations" },
      note: { k: "note" },
      tags: { k: "tags" },
      time_event_block: { k: "time_event_block" },
      vacation: {
        k: "vacation",
        name: "Shared",
        last_modified_time: "2026-06-15T09:00:00Z",
      },
    } as never);

    const result = await loader(loaderArgs(URL_PATH, PARAMS));

    expect(apiClient.vacations.vacationLoadPublic).toHaveBeenCalledWith({
      external_id: "ext",
    });
    expect(result).toMatchObject({
      contacts: { k: "contacts" },
      locations: { k: "locations" },
      note: { k: "note" },
      tags: { k: "tags" },
      timeEventBlock: { k: "time_event_block" },
      vacation: {
        k: "vacation",
        name: "Shared",
        last_modified_time: "2026-06-15T09:00:00Z",
      },
    });
    expect(result?.pageMeta).toMatchObject({
      name: "Shared",
      canonicalUrl: expect.stringContaining(URL_PATH),
    });
  });

  it("fills in what the owner did not share", async () => {
    apiClient.vacations.vacationLoadPublic.mockResolvedValue({
      time_event_block: { k: "time_event_block" },
      vacation: {
        k: "vacation",
        name: "Shared",
        last_modified_time: "2026-06-15T09:00:00Z",
      },
    } as never);

    expect(await loader(loaderArgs(URL_PATH, PARAMS))).toMatchObject({
      contacts: [],
      locations: [],
      note: null,
      tags: [],
    });
  });

  it("is not found when nothing is shared there", async () => {
    apiClient.vacations.vacationLoadPublic.mockRejectedValue(makeApiError(404));

    await expect(loader(loaderArgs(URL_PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});

describe("the published page of a vacation, shown", () => {
  itIsAPublishedPage(page, {
    path: "/publish/ext",
    pattern: "/publish/:externalId",
    entityType: NamedEntityTag.VACATION,
    loaderData: {
      vacation: aVacation("1"),
      note: aNote(),
      tags: [],
      contacts: [],
      locations: [],
    },
    shows: "By the sea",
    notFound: "Could not find published vacation ext!",
    error:
      "There was an error loading published vacation ext! Please try again!",
  });
});
