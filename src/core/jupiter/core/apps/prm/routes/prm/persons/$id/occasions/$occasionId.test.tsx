import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { Occasion, OccasionName } from "@jupiter/webapi-client";
import { OccasionKind, Schedulability } from "@jupiter/webapi-client";

import { makeApiError } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import { expectPost } from "#/core/testing/route-cases";
import { anOccasion } from "#/core/apps/prm/testing/prm";
import { aTag } from "#/core/common/sub/tags/testing/tag";
import * as page from "#/core/apps/prm/routes/prm/persons/$id/occasions/$occasionId";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/prm/persons/1/occasions/o1";
const PARAMS = { id: "1", occasionId: "o1" };
const PERSON = "/app/workspace/apps/prm/persons/1";

describe("the occasion page", () => {
  it("loads the occasion and its tags", async () => {
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);
    apiClient.prm.occasionLoad.mockResolvedValue({
      occasion: { ref_id: "o1" },
      tags: [],
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toEqual({
      occasion: { ref_id: "o1" },
      tags: [],
      allTags: [],
    });
  });

  it("is not found for an occasion that is not there", async () => {
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);
    apiClient.prm.occasionLoad.mockRejectedValue(makeApiError(404));

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it("saves the occasion and goes back to the person", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: {
        intent: "update",
        name: "Wedding",
        kind: OccasionKind.ANNIVERSARY,
        date: "2020-06-15",
        schedulability: Schedulability.NOT_SCHEDULABLE,
      },
      calls: "prm.occasionUpdate",
      with: expect.objectContaining({
        ref_id: "o1",
        name: { should_change: true, value: "Wedding" },
        kind: { should_change: true, value: OccasionKind.ANNIVERSARY },
        date: { should_change: true, value: "2020-06-15" },
      }),
      to: PERSON,
    });
  });

  it.each([
    ["archive", "occasionArchive"],
    ["remove", "occasionRemove"],
  ])("does %s", async (intent, method) => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent },
      calls: `prm.${method}`,
      with: { ref_id: "o1" },
      to: PERSON,
    });
  });
});

describe("the occasion page, shown", () => {
  const PATTERN = "/app/workspace/apps/prm/persons/:id/occasions/:occasionId";

  function show(occasion: Occasion) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      pattern: PATTERN,
      loaderData: { occasion, tags: [], allTags: [aTag("t", "Family")] },
      action: posts.action,
    });
    return { ...rendered, posts };
  }

  it("shows the occasion and saves it", async () => {
    const { user, posts } = show(
      anOccasion("o1", "20 Jun", { name: "Grace's birthday" as OccasionName }),
    );

    expect(await screen.findByLabelText("Name")).toHaveValue(
      "Grace's birthday",
    );
    await user.click(screen.getByRole("button", { name: "Save" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({ intent: "update", name: "Grace's birthday" });
  });

  it("changes nothing of an archived occasion", async () => {
    show(anOccasion("o1", "20 Jun", { archived: true }));

    expect(await screen.findByLabelText("Name")).toBeDisabled();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find occasion #o1!",
    error: "There was an error loading occasion #o1! Please try again!",
  });
});
