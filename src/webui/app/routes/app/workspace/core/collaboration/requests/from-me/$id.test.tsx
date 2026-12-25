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

import * as page from "~/routes/app/workspace/core/collaboration/requests/from-me/$id";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/core/collaboration/requests/from-me/r";
const PARAMS = { id: "r" };

describe("a request for access one made", () => {
  it("loads the request, what it is for and whose it is", async () => {
    apiClient.application.accessRequestLoad.mockResolvedValue({
      access_request: { ref_id: "r" },
      entity: { ref_id: "7" },
      owner: { ref_id: "ada" },
      can_cancel: true,
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toEqual({
      accessRequest: { ref_id: "r" },
      entity: { ref_id: "7" },
      owner: { ref_id: "ada" },
      canCancel: true,
    });
  });

  it("is not found for a request one cannot cancel", async () => {
    apiClient.application.accessRequestLoad.mockResolvedValue({
      can_cancel: false,
    } as never);

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it("cancels the request and goes back to the collaborations", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "cancel" },
      calls: "application.cancelAccessToEntity",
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

describe("the page of a request one made, shown", () => {
  function show(data: Record<string, unknown> = {}) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      pattern: "/app/workspace/core/collaboration/requests/from-me/:id",
      loaderData: {
        accessRequest: {
          ref_id: "r",
          access_level: AccessLevel.READER,
          status: AccessRequestStatus.REQUESTED,
        },
        entity: WALK,
        owner: BOB,
        canCancel: true,
        ...data,
      },
      action: posts.action,
    });
    return { posts, ...rendered };
  }

  it("says what one asked of whom, and how it stands", async () => {
    show();

    expect(await screen.findByDisplayValue("Walk")).toBeTruthy();
    expect(screen.getByDisplayValue(/Bob/u)).toBeTruthy();
    expect(screen.getByLabelText("Status")).toBeTruthy();
  });

  it("cancels the request, once confirmed, or not", async () => {
    const { posts, user } = show();

    await user.click(await screen.findByRole("button", { name: "Cancel" }));
    await user.click(
      await screen.findByRole("button", { name: "No", hidden: true }),
    );
    await expect.poll(() => screen.queryByText("Careful!")).toBeNull();
    await user.click(screen.getByRole("button", { name: "Cancel" }));
    await user.click(
      await screen.findByRole("button", { name: "Yes", hidden: true }),
    );

    await expect.poll(() => posts.last()).toMatchObject({ intent: "cancel" });
  });

  it("cannot be cancelled once decided", async () => {
    show({ canCancel: false });

    expect(await screen.findByDisplayValue("Walk")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Cancel" })).toBeNull();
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

  it("closes the dialog on escape", async () => {
    const { posts, user } = show();

    await user.click(await screen.findByRole("button", { name: "Cancel" }));
    expect(await screen.findByText("Careful!")).toBeTruthy();
    await user.keyboard("{Escape}");

    await expect.poll(() => screen.queryByText("Careful!")).toBeNull();
    expect(posts.all).toEqual([]);
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.application.cancelAccessToEntity.mockRejectedValue(
      makeApiError(422, validationErrorBody("ref_id", "Gone")),
    );

    expect(
      await page.action(actionArgs(PATH, { intent: "cancel" }, PARAMS)),
    ).toMatchObject({ theType: "some-error-no-data" });
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: "/app/workspace/core/collaboration/requests/from-me/:id",
    notFound: "Could not find access request r!",
    error: "There was an error loading the access request! Please try again!",
  });
});
