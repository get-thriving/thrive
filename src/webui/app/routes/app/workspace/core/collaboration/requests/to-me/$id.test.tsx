import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import {
  AccessLevel,
  AccessRequestStatus,
  NamedEntityTag,
} from "@jupiter/webapi-client";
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

import * as page from "~/routes/app/workspace/core/collaboration/requests/to-me/$id";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/core/collaboration/requests/to-me/r";
const PARAMS = { id: "r" };

describe("a request for access one got", () => {
  it.each([
    [true, false],
    [false, true],
  ])(
    "loads a request one can accept (%s) or reject (%s)",
    async (canAccept, canReject) => {
      apiClient.application.accessRequestLoad.mockResolvedValue({
        access_request: { ref_id: "r" },
        entity: { ref_id: "7" },
        requester: { ref_id: "bob" },
        can_accept: canAccept,
        can_reject: canReject,
      } as never);

      expect(await page.loader(loaderArgs(PATH, PARAMS))).toEqual({
        accessRequest: { ref_id: "r" },
        entity: { ref_id: "7" },
        requester: { ref_id: "bob" },
        canAccept,
        canReject,
      });
    },
  );

  it("is not found for a request one can do nothing with", async () => {
    apiClient.application.accessRequestLoad.mockResolvedValue({
      can_accept: false,
      can_reject: false,
    } as never);

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it.each([
    ["accept", "acceptAccessToEntity"],
    ["reject", "rejectAccessToEntity"],
  ])("does %s and goes back to the collaborations", async (intent, method) => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent },
      calls: `application.${method}`,
      with: { access_request_ref_id: "r" },
      to: "/app/workspace/core/collaboration",
    });
  });
});

const WALK = { ref_id: "3", name: "Walk", entity_tag: NamedEntityTag.HABIT };
const NOWHERE = {
  ref_id: "3",
  name: "Elsewhere",
  entity_tag: NamedEntityTag.OTHER,
};
const BOB = { ref_id: "2", name: "Bob", email_address: "bob@example.com" };

describe("the page of a request made of one, shown", () => {
  function show(data: Record<string, unknown> = {}) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      pattern: "/app/workspace/core/collaboration/requests/to-me/:id",
      loaderData: {
        accessRequest: {
          ref_id: "r",
          access_level: AccessLevel.READER,
          status: AccessRequestStatus.REQUESTED,
        },
        entity: WALK,
        requester: BOB,
        canAccept: true,
        canReject: true,
        ...data,
      },
      action: posts.action,
    });
    return { posts, ...rendered };
  }

  it.each([
    ["Yes", "accept"],
    ["No", "reject"],
  ])("answers the request with %s", async (button, intent) => {
    const { posts, user } = show();

    expect(await screen.findByDisplayValue(/Bob/u)).toBeTruthy();
    await user.click(screen.getByRole("button", { name: button }));

    await expect.poll(() => posts.last()).toMatchObject({ intent });
  });

  it("has nothing to answer once decided", async () => {
    show({ canAccept: false, canReject: false });

    expect(await screen.findByDisplayValue("Walk")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Yes" })).toBeNull();
  });

  it("opens the entity shared, if it has a page", async () => {
    const { user } = show();

    expect(await screen.findByDisplayValue("Walk")).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "Menu" }));
    expect(await screen.findByRole("menuitem", { name: /Open/u })).toBeTruthy();
  });

  it("has nothing to open for an entity with no page", async () => {
    const { user } = show({ entity: NOWHERE });

    expect(await screen.findByDisplayValue("Elsewhere")).toBeTruthy();
    const menu = screen.queryByRole("button", { name: "Menu" });
    if (menu !== null) {
      await user.click(menu);
    }
    expect(screen.queryByRole("menuitem", { name: /Open/u })).toBeNull();
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.application.acceptAccessToEntity.mockRejectedValue(
      makeApiError(422, validationErrorBody("ref_id", "Gone")),
    );

    expect(
      await page.action(actionArgs(PATH, { intent: "accept" }, PARAMS)),
    ).toMatchObject({ theType: "some-error-no-data" });
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: "/app/workspace/core/collaboration/requests/to-me/:id",
    notFound: "Could not find access request r!",
    error: "There was an error loading the access request! Please try again!",
  });
});
