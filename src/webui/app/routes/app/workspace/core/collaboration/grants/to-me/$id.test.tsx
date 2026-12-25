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

import * as page from "~/routes/app/workspace/core/collaboration/grants/to-me/$id";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/core/collaboration/grants/to-me/g";
const PARAMS = { id: "g" };

describe("a grant one was given", () => {
  it("loads the grant, what it is for and whose it is", async () => {
    apiClient.application.loadAccessGrant.mockResolvedValue({
      access_grant: { ref_id: "g" },
      entity: { ref_id: "7" },
      owner: { ref_id: "ada" },
      can_forget: true,
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toEqual({
      accessGrant: { ref_id: "g" },
      entity: { ref_id: "7" },
      owner: { ref_id: "ada" },
    });
  });

  it("is not found for a grant one cannot give up", async () => {
    apiClient.application.loadAccessGrant.mockResolvedValue({
      can_forget: false,
    } as never);

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it("gives the grant up and goes back to the collaborations", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: {
        intent: "forget",
        entityType: NamedEntityTag.DOC,
        entityRefId: "7",
      },
      calls: "application.removeGrantForEntity",
      with: {
        entity_type: NamedEntityTag.DOC,
        entity_ref_id: "7",
        access_grant_ref_id: "g",
      },
      to: "/app/workspace/core/collaboration",
    });
  });

  it("refuses an intent it does not know", async () => {
    await expect(
      page.action(
        actionArgs(
          PATH,
          { intent: "keep", entityType: NamedEntityTag.DOC, entityRefId: "7" },
          PARAMS,
        ),
      ),
    ).rejects.toMatchObject({ status: 400 });
  });
});

const WALK = { ref_id: "3", name: "Walk", entity_tag: NamedEntityTag.HABIT };
const NOWHERE = {
  ref_id: "3",
  name: "Elsewhere",
  entity_tag: NamedEntityTag.OTHER,
};
const BOB = { ref_id: "2", name: "Bob", email_address: "bob@example.com" };

describe("the page of a grant one was given, shown", () => {
  function show(data: Record<string, unknown> = {}) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      pattern: "/app/workspace/core/collaboration/grants/to-me/:id",
      loaderData: {
        accessGrant: { ref_id: "g", access_level: AccessLevel.READER },
        entity: WALK,
        owner: BOB,
        ...data,
      },
      action: posts.action,
    });
    return { posts, ...rendered };
  }

  it("says what is shared, and by whom", async () => {
    show();

    expect(await screen.findByDisplayValue("Walk")).toBeTruthy();
    expect(screen.getByDisplayValue(/Bob/u)).toBeTruthy();
  });

  it("forgets the grant, once confirmed, or not", async () => {
    const { posts, user } = show();

    await user.click(await screen.findByRole("button", { name: "Forget" }));
    await user.click(
      await screen.findByRole("button", { name: "No", hidden: true }),
    );
    await expect.poll(() => screen.queryByText("Careful!")).toBeNull();
    await user.click(screen.getByRole("button", { name: "Forget" }));
    await user.click(
      await screen.findByRole("button", { name: "Yes", hidden: true }),
    );

    await expect.poll(() => posts.last()).toMatchObject({ intent: "forget" });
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

    await user.click(await screen.findByRole("button", { name: "Forget" }));
    expect(await screen.findByText("Careful!")).toBeTruthy();
    await user.keyboard("{Escape}");

    await expect.poll(() => screen.queryByText("Careful!")).toBeNull();
    expect(posts.all).toEqual([]);
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.application.removeGrantForEntity.mockRejectedValue(
      makeApiError(422, validationErrorBody("ref_id", "Gone")),
    );

    expect(
      await page.action(
        actionArgs(
          PATH,
          {
            intent: "forget",
            entityType: NamedEntityTag.HABIT,
            entityRefId: "3",
          },
          PARAMS,
        ),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: "/app/workspace/core/collaboration/grants/to-me/:id",
    notFound: "Could not find access grant g!",
    error: "There was an error loading the access grant! Please try again!",
  });
});
