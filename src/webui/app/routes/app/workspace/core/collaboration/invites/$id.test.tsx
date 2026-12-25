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

import * as page from "~/routes/app/workspace/core/collaboration/invites/$id";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/core/collaboration/invites/i";
const PARAMS = { id: "i" };

describe("an invite", () => {
  it("loads the invite, its grant, what it is for and whose it is", async () => {
    apiClient.application.accessInviteLoad.mockResolvedValue({
      access_invite: { ref_id: "i" },
      access_grant: { ref_id: "g" },
      entity: { ref_id: "7" },
      owner: { ref_id: "ada" },
      can_cancel: false,
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toEqual({
      accessInvite: { ref_id: "i" },
      accessGrant: { ref_id: "g" },
      entity: { ref_id: "7" },
      owner: { ref_id: "ada" },
      canCancel: false,
    });
  });

  it("is not found for an invite that is not there", async () => {
    apiClient.application.accessInviteLoad.mockRejectedValue(makeApiError(404));

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it.each([
    ["acknowledge", "acknowledgeAccessInvite"],
    ["cancel", "cancelAccessInvite"],
  ])("does %s and goes back to the collaborations", async (intent, method) => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent },
      calls: `application.${method}`,
      with: { access_invite_ref_id: "i" },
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

describe("the page of an invite, shown", () => {
  function show(data: Record<string, unknown> = {}) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      pattern: "/app/workspace/core/collaboration/invites/:id",
      loaderData: {
        accessInvite: { ref_id: "i" },
        accessGrant: { ref_id: "g", access_level: AccessLevel.WRITER },
        entity: WALK,
        owner: BOB,
        canCancel: true,
        ...data,
      },
      action: posts.action,
    });
    return { posts, ...rendered };
  }

  it("says who invites one to what, and acknowledges it", async () => {
    const { posts, user } = show();

    expect(await screen.findByDisplayValue("Walk")).toBeTruthy();
    expect(screen.getByDisplayValue(/Bob/u)).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "OK" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({ intent: "acknowledge" });
  });

  it("cancels the invite, once confirmed, or not", async () => {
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

  it("cannot be cancelled when that is not allowed, nor opened with no page", async () => {
    show({ canCancel: false, entity: NOWHERE });

    expect(await screen.findByDisplayValue("Elsewhere")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Cancel" })).toBeNull();
    expect(screen.queryByRole("link", { name: /Open/u })).toBeNull();
  });

  it("links the entity shared, if it has a page", async () => {
    show();

    expect(
      (await screen.findAllByRole("link")).some(
        (link) =>
          link.getAttribute("href") === "/app/workspace/apps/habits/habits/3",
      ),
    ).toBe(true);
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
    apiClient.application.acknowledgeAccessInvite.mockRejectedValue(
      makeApiError(422, validationErrorBody("ref_id", "Gone")),
    );

    expect(
      await page.action(actionArgs(PATH, { intent: "acknowledge" }, PARAMS)),
    ).toMatchObject({ theType: "some-error-no-data" });
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: "/app/workspace/core/collaboration/invites/:id",
    notFound: "Could not find access invite i!",
    error: "There was an error loading the access invite! Please try again!",
  });
});
