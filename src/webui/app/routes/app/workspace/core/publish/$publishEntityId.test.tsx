import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { aPublishEntity } from "@jupiter/core/common/sub/publish/testing/publish-entity";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import {
  itExplainsLoadErrors,
  recordPosts,
} from "@jupiter/core/testing/route-page";
import { expectPost } from "@jupiter/core/testing/route-cases";

import * as page from "~/routes/app/workspace/core/publish/$publishEntityId";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/core/publish/p";
const PARAMS = { publishEntityId: "p" };

describe("the published entity page", () => {
  it("loads it, archived or not", async () => {
    apiClient.publish.publishEntityLoad.mockResolvedValue({
      publish_entity: { ref_id: "p" },
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toEqual({
      publishEntity: { ref_id: "p" },
    });
    expect(apiClient.publish.publishEntityLoad).toHaveBeenCalledWith({
      ref_id: "p",
      allow_archived: true,
    });
  });

  it("is not found for one that is not there", async () => {
    apiClient.publish.publishEntityLoad.mockRejectedValue(makeApiError(404));

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it.each([
    ["activate-publish", "publishEntityActivate"],
    ["to-draft-publish", "publishEntityToDraft"],
  ] as const)("does %s and stays on it", async (intent, method) => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent, publishEntityRefId: "p" },
      calls: `publish.${method}`,
      with: { ref_id: "p" },
      to: PATH,
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.publish.publishEntityActivate.mockRejectedValue(
      makeApiError(402, validationErrorBody("body", "Needs a license")),
    );

    expect(
      await page.action(
        actionArgs(
          PATH,
          { intent: "activate-publish", publishEntityRefId: "p" },
          PARAMS,
        ),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});

describe("the published entity page, shown", () => {
  function showPublished(archived = false) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      pattern: "/app/workspace/core/publish/:publishEntityId",
      loaderData: { publishEntity: aPublishEntity({ ref_id: "p", archived }) },
      action: posts.action,
    });
    return { posts, ...rendered };
  }

  it("shows the share, and moves it to draft", async () => {
    const { posts, user } = showPublished();

    await user.click(
      await screen.findByRole("button", { name: "Move to Draft" }),
    );

    await expect
      .poll(() => posts.last())
      .toMatchObject({
        publishEntityRefId: "p",
      });
  });

  it("takes nothing for an archived share", async () => {
    showPublished(true);

    expect(
      await screen.findByRole("button", { name: "Move to Draft" }),
    ).toBeDisabled();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: "/app/workspace/core/publish/:publishEntityId",
    notFound: "Could not find shared entity p!",
    error: "There was an error loading shared entity p! Please try again!",
  });
});
