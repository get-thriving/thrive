// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { expectPost, withSummaries } from "#/core/testing/route-cases";
import { action, loader } from "#/core/apps/life_plan/routes/life-plan";
import { makeIntent } from "#/core/infra/intent";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/life-plan";

describe("the life plan page's loader", () => {
  it("loads the vision and every part of the life plan", async () => {
    withSummaries([], { life_plan: { ref_id: "lp" } });
    apiClient.lifePlan.visionLoadActive.mockResolvedValue({
      vision: { ref_id: "v" },
      note: { ref_id: "n" },
    } as never);
    for (const [method, key] of [
      ["aspectFind", "a"],
      ["chapterFind", "c"],
      ["goalFind", "g"],
      ["milestoneFind", "m"],
    ] as const) {
      apiClient.lifePlan[method].mockResolvedValue({
        entries: [{ ref_id: key }],
      } as never);
    }

    expect(await loader(loaderArgs(PATH))).toEqual({
      lifePlan: { ref_id: "lp" },
      activeVision: { ref_id: "v" },
      activeVisionNote: { ref_id: "n" },
      aspects: [{ ref_id: "a" }],
      chapters: [{ ref_id: "c" }],
      goals: [{ ref_id: "g" }],
      milestones: [{ ref_id: "m" }],
    });
  });
});

describe("the life plan page's action", () => {
  it("puts an aspect's children in a new order", async () => {
    await expectPost(action, {
      path: PATH,
      form: {
        intent: makeIntent("reorder", {
          refId: "1",
          newOrderOfChildAspects: ["3", "2"],
        }),
      },
      calls: "lifePlan.aspectReorderChildren",
      with: { ref_id: "1", new_order_of_child_aspects: ["3", "2"] },
      to: PATH,
    });
  });

  it("does not reorder without the order", async () => {
    await expect(
      action(
        actionArgs(PATH, { intent: makeIntent("reorder", { refId: "1" }) }),
      ),
    ).rejects.toThrow("Missing required arguments!");
    expect(apiClient.lifePlan.aspectReorderChildren).not.toHaveBeenCalled();
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.lifePlan.aspectReorderChildren.mockRejectedValue(
      makeApiError(422, validationErrorBody("ref_id", "Not a child")),
    );

    expect(
      await action(
        actionArgs(PATH, {
          intent: makeIntent("reorder", {
            refId: "1",
            newOrderOfChildAspects: ["2"],
          }),
        }),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});
