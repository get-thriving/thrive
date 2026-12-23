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
} from "#/core/apps/life_plan/routes/life-plan/chapters/$id";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/life-plan/chapters/5";
const PARAMS = { id: "5" };

describe("the chapter page's loader", () => {
  it("loads the chapter, its note and tags", async () => {
    withSummaries([], {
      root_aspect: { ref_id: "1" },
      aspects: [{ ref_id: "1" }],
    });
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);
    apiClient.lifePlan.chapterLoad.mockResolvedValue({
      chapter: { ref_id: "5" },
      tags: [{ ref_id: "t" }],
      note: { ref_id: "n" },
    } as never);

    expect(await loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      rootAspect: { ref_id: "1" },
      chapter: { ref_id: "5" },
      tags: [{ ref_id: "t" }],
      note: { ref_id: "n" },
    });
  });

  it("is not found for a chapter that is not there", async () => {
    withSummaries();
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);
    apiClient.lifePlan.chapterLoad.mockRejectedValue(makeApiError(404));

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});

describe("the chapter page's action", () => {
  it("saves the chapter", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: {
        intent: "update",
        name: "University",
        aspect: "2",
        startDate: "2026-09-01",
        endDate: "2030-06-30",
      },
      calls: "lifePlan.chapterUpdate",
      with: {
        ref_id: "5",
        name: { should_change: true, value: "University" },
        aspect_ref_id: { should_change: true, value: "2" },
        start_date: { should_change: true, value: "2026-09-01" },
        end_date: { should_change: true, value: "2030-06-30" },
      },
      to: PATH,
    });
  });
  it("adds a note and stays on the Chapter", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "create-note" },
      calls: "notes.noteCreate",
      with: { owner: "Chapter:std:5", content: [] },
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
        calls: `lifePlan.chapter${verb}`,
        with: { ref_id: "5" },
        to: "/app/workspace/apps/life-plan/chapters",
      });
    },
  );
});
