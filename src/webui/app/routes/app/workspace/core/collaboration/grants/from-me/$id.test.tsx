import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { AccessLevel, NamedEntityTag } from "@jupiter/webapi-client";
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

import * as page from "~/routes/app/workspace/core/collaboration/grants/from-me/$id";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/core/collaboration/grants/from-me/g";
const PARAMS = { id: "g" };

describe("a grant one gave", () => {
  it("loads the grant, what it is for and who has it", async () => {
    apiClient.application.loadAccessGrant.mockResolvedValue({
      access_grant: { ref_id: "g" },
      entity: { ref_id: "7" },
      grantee: { ref_id: "bob" },
      can_revoke: true,
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toEqual({
      accessGrant: { ref_id: "g" },
      entity: { ref_id: "7" },
      grantee: { ref_id: "bob" },
    });
  });

  it("is not found for a grant one cannot take back", async () => {
    apiClient.application.loadAccessGrant.mockResolvedValue({
      access_grant: { ref_id: "g" },
      can_revoke: false,
    } as never);

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it("saves what the grant allows as its row, and stays", async () => {
    apiClient.application.updateGrantForEntity.mockResolvedValue({} as never);

    const result = await page.action(
      actionArgs(
        PATH,
        {
          intent: "row",
          row: "access",
          accessLevel: AccessLevel.COMMENTER,
          entityType: NamedEntityTag.DOC,
          entityRefId: "7",
        },
        PARAMS,
      ),
    );

    expect(apiClient.application.updateGrantForEntity).toHaveBeenCalledWith({
      entity_type: NamedEntityTag.DOC,
      entity_ref_id: "7",
      access_grant_ref_id: "g",
      access_level: AccessLevel.COMMENTER,
    });
    expect(result).toEqual({ theType: "no-error-no-data" });
  });

  it("says what the WebAPI refused about a row", async () => {
    apiClient.application.updateGrantForEntity.mockRejectedValue(
      makeApiError(422, validationErrorBody("access_level", "Not allowed")),
    );

    expect(
      await page.action(
        actionArgs(
          PATH,
          {
            intent: "row",
            row: "access",
            accessLevel: AccessLevel.READER,
            entityType: NamedEntityTag.DOC,
            entityRefId: "7",
          },
          PARAMS,
        ),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });

  it("takes the grant back and goes back to the collaborations", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: {
        intent: "revoke",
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

  it("shows what the WebAPI refused", async () => {
    apiClient.application.removeGrantForEntity.mockRejectedValue(
      makeApiError(422, validationErrorBody("body", "Not allowed")),
    );

    expect(
      await page.action(
        actionArgs(
          PATH,
          {
            intent: "revoke",
            entityType: NamedEntityTag.DOC,
            entityRefId: "7",
          },
          PARAMS,
        ),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});

const WALK = { ref_id: "3", name: "Walk", entity_tag: NamedEntityTag.HABIT };
const NOWHERE = {
  ref_id: "3",
  name: "Elsewhere",
  entity_tag: NamedEntityTag.OTHER,
};
const BOB = { ref_id: "2", name: "Bob", email_address: "bob@example.com" };

describe("the page of a grant one gave, shown", () => {
  function show(data: Record<string, unknown> = {}) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      pattern: "/app/workspace/core/collaboration/grants/from-me/:id",
      loaderData: {
        accessGrant: { ref_id: "g", access_level: AccessLevel.WRITER },
        entity: WALK,
        grantee: BOB,
        ...data,
      },
      action: posts.action,
    });
    return { posts, ...rendered };
  }

  it("says what is shared with whom, and saves the access as a row, with no Save", async () => {
    const { posts, user } = show();

    expect(await screen.findByDisplayValue("Walk")).toBeTruthy();
    expect(screen.getByDisplayValue(/Bob/u)).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
    await user.click(screen.getByRole("button", { name: "Commenter" }));

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "row",
        row: "access",
        accessLevel: AccessLevel.COMMENTER,
        entityType: NamedEntityTag.HABIT,
        entityRefId: "3",
      });
  });

  it("revokes the grant, once confirmed, or not", async () => {
    const { posts, user } = show();

    await user.click(await screen.findByRole("button", { name: "Revoke" }));
    await user.click(
      await screen.findByRole("button", { name: "No", hidden: true }),
    );
    await expect.poll(() => screen.queryByText("Careful!")).toBeNull();
    await user.click(screen.getByRole("button", { name: "Revoke" }));
    await user.click(
      await screen.findByRole("button", { name: "Yes", hidden: true }),
    );

    await expect.poll(() => posts.last()).toMatchObject({ intent: "revoke" });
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

    await user.click(await screen.findByRole("button", { name: "Revoke" }));
    expect(await screen.findByText("Careful!")).toBeTruthy();
    await user.keyboard("{Escape}");

    await expect.poll(() => screen.queryByText("Careful!")).toBeNull();
    expect(posts.all).toEqual([]);
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: "/app/workspace/core/collaboration/grants/from-me/:id",
    notFound: "Could not find access grant g!",
    error: "There was an error loading the access grant! Please try again!",
  });
});
