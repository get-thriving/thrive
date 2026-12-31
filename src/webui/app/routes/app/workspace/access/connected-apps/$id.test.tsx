import { screen } from "@testing-library/react";
import { OAuthGrantStatus } from "@jupiter/webapi-client";
import { describe, expect, it, vi } from "vitest";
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

import * as page from "~/routes/app/workspace/access/connected-apps/$id";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/access/connected-apps/g";
const PARAMS = { id: "g" };

describe("the page of an app one let in", () => {
  it("loads the grant, archived or not", async () => {
    apiClient.auth.oAuthGrantLoad.mockResolvedValue({
      oauth_grant: { ref_id: "g" },
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toEqual({
      oauthGrant: { ref_id: "g" },
    });
    expect(apiClient.auth.oAuthGrantLoad).toHaveBeenCalledWith({
      ref_id: "g",
      allow_archived: true,
    });
  });

  it("is not found for a grant that is not there", async () => {
    apiClient.auth.oAuthGrantLoad.mockRejectedValue(makeApiError(404));

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it("takes the app's access away and goes back to the access page", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "revoke" },
      calls: "auth.oAuthGrantArchive",
      with: { ref_id: "g" },
      to: "/app/workspace/access",
    });
  });

  it("refuses an intent it does not know", async () => {
    await expect(
      page.action(actionArgs(PATH, { intent: "extend" }, PARAMS)),
    ).rejects.toMatchObject({ status: 400 });
  });
});

describe("revoking an app one let in", () => {
  it("shows what the WebAPI refused", async () => {
    apiClient.auth.oAuthGrantArchive.mockRejectedValue(
      makeApiError(422, validationErrorBody("ref_id", "Gone")),
    );

    expect(
      await page.action(actionArgs(PATH, { intent: "revoke" }, PARAMS)),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});

describe("the page of an app one let in, shown", () => {
  function showGrant(grant: Record<string, unknown> = {}) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      pattern: "/app/workspace/access/connected-apps/:id",
      loaderData: {
        oauthGrant: {
          ref_id: "g",
          client_id: "claude-desktop",
          status: OAuthGrantStatus.ACTIVE,
          created_time: "2026-06-01T09:00:00Z",
          refresh_issued_time: "2026-06-10T09:00:00Z",
          expires_time: "2026-07-10T09:00:00Z",
          ...grant,
        },
      },
      action: posts.action,
    });
    return { posts, ...rendered };
  }

  it("shows the app, when it last refreshed and when it stops, and revokes it", async () => {
    const { posts, user } = showGrant();

    expect(
      (await screen.findAllByText("claude-desktop")).length,
    ).toBeGreaterThan(0);
    expect(screen.getByText(/Last refreshed/u)).toBeTruthy();
    expect(screen.getByText(/Stops working without use on/u)).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "Revoke access" }));

    await expect.poll(() => posts.last()).toEqual({ intent: "revoke" });
  });

  it("offers nothing more for a revoked app, never refreshed", async () => {
    showGrant({
      status: OAuthGrantStatus.REVOKED,
      refresh_issued_time: null,
    });

    expect(
      (await screen.findAllByText("claude-desktop")).length,
    ).toBeGreaterThan(0);
    expect(screen.queryByText(/Last refreshed/u)).toBeNull();
    expect(screen.queryByText(/Stops working/u)).toBeNull();
    expect(screen.queryByRole("button", { name: "Revoke access" })).toBeNull();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: "/app/workspace/access/connected-apps/:id",
    notFound: "Could not find connected app g!",
    error: "There was an error loading the connected app! Please try again!",
  });
});
