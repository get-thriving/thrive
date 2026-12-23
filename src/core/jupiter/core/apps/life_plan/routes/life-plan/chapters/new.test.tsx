// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import {
  expectPost,
  locationOf,
  withSummaries,
} from "#/core/testing/route-cases";
import { CREATE_AND_ANOTHER_INTENT } from "#/core/infra/create-and-another";
import {
  action,
  loader,
} from "#/core/apps/life_plan/routes/life-plan/chapters/new";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/life-plan/chapters/new";
const FORM = {
  name: "University",
  aspect: "2",
  startDate: "2026-09-01",
  endDate: "2030-06-30",
};

describe("the new chapter page", () => {
  it("loads the aspects to put it under", async () => {
    withSummaries([], {
      root_aspect: { ref_id: "1" },
      aspects: [{ ref_id: "1" }, { ref_id: "2" }],
    });

    expect(await loader(loaderArgs(PATH))).toMatchObject({
      allAspects: [{ ref_id: "1" }, { ref_id: "2" }],
    });
  });

  it("makes the chapter and opens it", async () => {
    await expectPost(action, {
      path: PATH,
      form: FORM,
      calls: "lifePlan.chapterCreate",
      with: {
        name: "University",
        aspect_ref_id: "2",
        start_date: "2026-09-01",
        end_date: "2030-06-30",
      },
      returns: { new_chapter: { ref_id: "9" } },
      to: "/app/workspace/apps/life-plan/chapters/9",
    });
  });

  it("comes back to make another", async () => {
    apiClient.lifePlan.chapterCreate.mockResolvedValue({
      new_chapter: { ref_id: "9" },
    } as never);

    const result = await action(
      actionArgs(PATH, { ...FORM, intent: CREATE_AND_ANOTHER_INTENT }),
    );

    expect(locationOf(result)).toMatch(/chapters\/new\?/u);
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.lifePlan.chapterCreate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(await action(actionArgs(PATH, FORM))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
