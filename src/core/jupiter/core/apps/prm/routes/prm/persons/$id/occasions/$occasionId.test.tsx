// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { OccasionKind, Schedulability } from "@jupiter/webapi-client";

import { makeApiError } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { expectPost } from "#/core/testing/route-cases";
import {
  action,
  loader,
} from "#/core/apps/prm/routes/prm/persons/$id/occasions/$occasionId";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/prm/persons/1/occasions/o1";
const PARAMS = { id: "1", occasionId: "o1" };
const PERSON = "/app/workspace/apps/prm/persons/1";

describe("the occasion page", () => {
  it("loads the occasion and its tags", async () => {
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);
    apiClient.prm.occasionLoad.mockResolvedValue({
      occasion: { ref_id: "o1" },
      tags: [],
    } as never);

    expect(await loader(loaderArgs(PATH, PARAMS))).toEqual({
      occasion: { ref_id: "o1" },
      tags: [],
      allTags: [],
    });
  });

  it("is not found for an occasion that is not there", async () => {
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);
    apiClient.prm.occasionLoad.mockRejectedValue(makeApiError(404));

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it("saves the occasion and goes back to the person", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: {
        intent: "update",
        name: "Wedding",
        kind: OccasionKind.ANNIVERSARY,
        date: "2020-06-15",
        schedulability: Schedulability.NOT_SCHEDULABLE,
      },
      calls: "prm.occasionUpdate",
      with: expect.objectContaining({
        ref_id: "o1",
        name: { should_change: true, value: "Wedding" },
        kind: { should_change: true, value: OccasionKind.ANNIVERSARY },
        date: { should_change: true, value: "2020-06-15" },
      }),
      to: PERSON,
    });
  });

  it.each([
    ["archive", "occasionArchive"],
    ["remove", "occasionRemove"],
  ])("does %s", async (intent, method) => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent },
      calls: `prm.${method}`,
      with: { ref_id: "o1" },
      to: PERSON,
    });
  });
});
