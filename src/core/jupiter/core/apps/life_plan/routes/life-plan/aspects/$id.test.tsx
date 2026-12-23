// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { makeApiError } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import {
  ARCHIVE_AND_REMOVE_INTENTS,
  expectPost,
  withSummaries,
} from "#/core/testing/route-cases";
import {
  action,
  loader,
} from "#/core/apps/life_plan/routes/life-plan/aspects/$id";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/life-plan/aspects/5";
const PARAMS = { id: "5" };

describe("the aspect page's loader", () => {
  it("loads the aspect, its note and tags", async () => {
    withSummaries([], {
      root_aspect: { ref_id: "1" },
      aspects: [{ ref_id: "1" }],
    });
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);
    apiClient.lifePlan.aspectLoad.mockResolvedValue({
      aspect: { ref_id: "5" },
      tags: [{ ref_id: "t" }],
      note: { ref_id: "n" },
    } as never);

    expect(await loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      rootAspect: { ref_id: "1" },
      aspect: { ref_id: "5" },
      tags: [{ ref_id: "t" }],
      note: { ref_id: "n" },
    });
  });

  it("is not found for a aspect that is not there", async () => {
    withSummaries();
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);
    apiClient.lifePlan.aspectLoad.mockRejectedValue(makeApiError(404));

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});

describe("the aspect page's action", () => {
  it("renames the aspect and moves it under another", async () => {
    apiClient.lifePlan.aspectLoad.mockResolvedValue({
      aspect: { ref_id: "5", parent_aspect_ref_id: "1" },
    } as never);

    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "update", name: "Health", parentAspectRefId: "2" },
      calls: "lifePlan.aspectUpdate",
      with: {
        ref_id: "5",
        name: { should_change: true, value: "Health" },
        parent_aspect_ref_id: { should_change: true, value: "2" },
      },
      to: PATH,
    });
  });

  it("leaves it where it is when the parent is the same", async () => {
    apiClient.lifePlan.aspectLoad.mockResolvedValue({
      aspect: { ref_id: "5", parent_aspect_ref_id: "1" },
    } as never);

    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "update", name: "Health", parentAspectRefId: "1" },
      calls: "lifePlan.aspectUpdate",
      with: expect.objectContaining({
        parent_aspect_ref_id: { should_change: false, value: "1" },
      }),
      to: PATH,
    });
  });

  it("adds a note and stays on the Aspect", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "create-note" },
      calls: "notes.noteCreate",
      with: { owner: "Aspect:std:5", content: [] },
      to: PATH,
    });
  });

  it.each(ARCHIVE_AND_REMOVE_INTENTS)(
    "does %s and goes back to the list",
    async (intent, verb) => {
      await expectPost(action, {
        path: PATH,
        params: PARAMS,
        form: { intent },
        calls: `lifePlan.aspect${verb}`,
        with: { ref_id: "5" },
        to: "/app/workspace/apps/life-plan/aspects",
      });
    },
  );
});
