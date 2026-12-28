import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { Occasion, OccasionName } from "@jupiter/webapi-client";
import { OccasionKind } from "@jupiter/webapi-client";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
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

  it("saves one row, changing only its fields, and stays", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "row", row: "date", date: "15 Jun" },
      calls: "prm.occasionUpdate",
      with: expect.objectContaining({
        ref_id: "o1",
        date: { should_change: true, value: "15 Jun" },
        name: { should_change: false },
        kind: { should_change: false },
      }),
      to: null,
    });
  });

  it("changes its kind", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "row", row: "kind", kind: OccasionKind.ANNIVERSARY },
      calls: "prm.occasionUpdate",
      with: expect.objectContaining({
        kind: { should_change: true, value: OccasionKind.ANNIVERSARY },
      }),
      to: null,
    });
  });

  it("says what the WebAPI refused about a row", async () => {
    apiClient.prm.occasionUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(
      await page.action(
        actionArgs(PATH, { intent: "row", row: "name", name: "x" }, PARAMS),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });

  it("syncs through its person, and stays", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "gen" },
      calls: "prm.personRegen",
      with: { ref_id: "1" },
      to: null,
    });
  });

  it("puts the occasion back as its tasks have it", async () => {
    apiClient.prm.occasionLoad.mockResolvedValue({
      occasion: anOccasion("o1", "20 Jun", {
        date: "1 Nov" as never,
        sync_pending_since: "2026-06-02T09:00:00Z" as never,
      }),
    } as never);
    apiClient.prm.occasionUpdate.mockResolvedValue({} as never);

    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "put-back" },
      calls: "prm.occasionUpdate",
      with: expect.objectContaining({
        ref_id: "o1",
        date: { should_change: true, value: "1 Nov" },
      }),
      to: null,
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

  it("saves the name as its row alone, with no Save", async () => {
    const { user, posts } = show(
      anOccasion("o1", "20 Jun", { name: "Grace's birthday" as OccasionName }),
    );

    const name = await screen.findByRole("textbox", { name: "Name" });
    expect(name).toHaveValue("Grace's birthday");
    await user.clear(name);
    await user.type(name, "Name day{Enter}");

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "name", name: "Name day" });
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
  });

  it("says what a sync would change, once the occasion has moved on", async () => {
    const moved = anOccasion("o1", "20 Jun", {
      sync_pending_since: "2026-06-02T09:00:00Z" as never,
    });
    show({ ...moved, synced: { ...moved.synced, date: "1 Nov" as never } });

    expect(await screen.findByText(/Birthday · not synced/u)).toBeTruthy();
    expect(document.querySelector("#occasion-sync-now")).toBeTruthy();
    // The row and the change list both name it.
    expect(screen.getAllByText("Date")).toHaveLength(2);
    expect(screen.getByText(/1 Nov/u)).toBeTruthy();
  });

  it("changes nothing of an archived occasion", async () => {
    show(anOccasion("o1", "20 Jun", { archived: true }));

    expect(await screen.findByRole("textbox", { name: "Name" })).toBeDisabled();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find occasion #o1!",
    error: "There was an error loading occasion #o1! Please try again!",
  });
});

describe("the occasion page's revalidation", () => {
  const after = (form: Record<string, string>) => {
    const formData = new FormData();
    for (const [key, value] of Object.entries(form)) {
      formData.set(key, value);
    }
    const url = new URL(PATH, "http://localhost");
    return page.shouldRevalidate!({
      currentUrl: url,
      nextUrl: url,
      currentParams: {},
      nextParams: {},
      formMethod: "POST",
      formAction: PATH,
      formData,
      defaultShouldRevalidate: true,
    } as never);
  };

  it("loads it again after a row its tasks copy, for the Sync section", () => {
    expect(after({ intent: "row", row: "date" })).toBe(true);
  });

  it("does not after another row, as the row shows it", () => {
    expect(after({ intent: "row", row: "calendar" })).toBe(false);
  });
});
