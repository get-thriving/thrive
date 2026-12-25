import { VisionStatus } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { makeApiError } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import { expectPost } from "#/core/testing/route-cases";
import { aNote } from "#/core/common/sub/notes/testing/note";
import * as page from "#/core/apps/life_plan/routes/life-plan/visions/$id";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/life-plan/visions/4";
const PARAMS = { id: "4" };

describe("the vision page", () => {
  it("loads the vision and its note", async () => {
    apiClient.lifePlan.visionLoad.mockResolvedValue({
      vision: { ref_id: "4" },
      note: { ref_id: "n" },
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toEqual({
      vision: { ref_id: "4" },
      note: { ref_id: "n" },
    });
  });

  it("is not found for a vision that is not there", async () => {
    apiClient.lifePlan.visionLoad.mockRejectedValue(makeApiError(404));

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it.each([
    ["mark-draft-as-active", "visionMarkDraftAsActive"],
    ["archive", "visionArchive"],
    ["remove", "visionRemove"],
  ])("does %s and goes back to the life plan", async (intent, method) => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent },
      calls: `lifePlan.${method}`,
      with: { ref_id: "4" },
      to: "/app/workspace/apps/life-plan",
    });
  });
});

describe("the vision page, shown", () => {
  const PATTERN = "/app/workspace/apps/life-plan/visions/:id";

  function show(status: VisionStatus, archived = false) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      pattern: PATTERN,
      loaderData: {
        vision: { ref_id: "4", name: "Calm", status, archived },
        note: aNote(),
      },
      action: posts.action,
    });
    return { ...rendered, posts };
  }

  it("makes a draft the active vision", async () => {
    const { user, posts } = show(VisionStatus.DRAFT);

    expect(await screen.findByText(/Walk at dawn/u)).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "Mark as Active" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({
        intent: "mark-draft-as-active",
      });
  });

  it.each([VisionStatus.ACTIVE, VisionStatus.OLD])(
    "does not make an %s vision active again",
    async (status) => {
      show(status);

      expect(
        await screen.findByRole("button", { name: "Mark as Active" }),
      ).toBeDisabled();
    },
  );

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find vision #4!",
    error: "There was an error loading vision #4! Please try again!",
  });
});
