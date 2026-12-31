import { screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { NamedEntityTag, PublishEntityStatus } from "@jupiter/webapi-client";
import { aPublishEntity } from "@jupiter/core/common/sub/publish/testing/publish-entity";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import { itExplainsLoadErrors } from "@jupiter/core/testing/route-page";

import * as page from "~/routes/app/workspace/core/publish";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

describe("the published entities list", () => {
  it("loads what is published and the kinds of entity that can be", async () => {
    apiClient.publish.publishEntityFind.mockResolvedValue({
      publish_entities: [{ ref_id: "p" }],
    } as never);
    apiClient.publish.publishEntityLoadSettings.mockResolvedValue({
      allowed_publish_owner_entity_types: [NamedEntityTag.DOC],
    } as never);

    expect(
      await page.loader(loaderArgs("/app/workspace/core/publish")),
    ).toEqual({
      publishEntities: [{ ref_id: "p" }],
      publishOwnerFilterTags: [NamedEntityTag.DOC],
    });
    expect(apiClient.publish.publishEntityFind).toHaveBeenCalledWith(
      expect.objectContaining({ allow_archived: false }),
    );
  });
});

describe("the published entities list, shown", () => {
  const ENTITIES = [
    aPublishEntity({ ref_id: "1", external_id: "zz" }),
    aPublishEntity({
      ref_id: "2",
      external_id: "bb",
      owner: `${NamedEntityTag.DOC}:std:5`,
      status: PublishEntityStatus.DRAFT,
    }),
    aPublishEntity({ ref_id: "3", external_id: "aa" }),
  ];

  function showPublished(publishEntities: unknown[]) {
    return renderRoute(page, {
      path: "/app/workspace/core/publish",
      loaderData: {
        publishEntities,
        publishOwnerFilterTags: [NamedEntityTag.BIG_PLAN, NamedEntityTag.DOC],
      },
    });
  }

  function cardLinks() {
    return screen
      .queryAllByRole("link")
      .map((link) => link.getAttribute("href")?.split("?")[0])
      .filter((href) => href?.startsWith("/app/workspace/core/publish/"));
  }

  it("lists them by the kind of entity, then by their link", async () => {
    showPublished(ENTITIES);

    await expect
      .poll(cardLinks)
      .toEqual([
        "/app/workspace/core/publish/3",
        "/app/workspace/core/publish/1",
        "/app/workspace/core/publish/2",
      ]);
    const views = screen.getAllByRole("link", { name: "View" });
    expect(views[0].getAttribute("href")).toMatch(/aa$/u);
    expect(screen.getByText("draft")).toBeTruthy();
  });

  it("opens the share itself, not its card, from View", async () => {
    const { user } = showPublished(ENTITIES);

    const views = await screen.findAllByRole("link", { name: "View" });
    await user.click(views[0]);

    expect(cardLinks()).toHaveLength(3);
  });

  it("shows only the kinds of entity picked", async () => {
    const { user } = showPublished(ENTITIES);

    await user.click(
      await screen.findByRole("combobox", { name: "Entity type" }),
    );
    await user.click(
      within(screen.getByRole("listbox")).getByRole("option", {
        name: /Doc/u,
      }),
    );

    await expect.poll(cardLinks).toEqual(["/app/workspace/core/publish/2"]);
  });

  it("says when there are none", async () => {
    showPublished([]);

    expect(await screen.findByText("No Shared Entities")).toBeTruthy();
  });

  itExplainsLoadErrors(page, {
    path: "/app/workspace/core/publish",
    error: "There was an error loading the shared entities! Please try again!",
  });
});
