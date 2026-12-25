import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { makeApiError } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import {
  ARCHIVE_AND_REMOVE_INTENTS,
  expectPost,
  withSummaries,
} from "#/core/testing/route-cases";
import { aNote } from "#/core/common/sub/notes/testing/note";
import { aTag } from "#/core/common/sub/tags/testing/tag";
import { aMilestone, anAspect } from "#/core/apps/life_plan/testing/life-plan";
import * as page from "#/core/apps/life_plan/routes/life-plan/milestones/$id";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/life-plan/milestones/5";
const PATTERN = "/app/workspace/apps/life-plan/milestones/:id";
const PARAMS = { id: "5" };

describe("the milestone page's loader", () => {
  it("loads the milestone, its note and tags", async () => {
    withSummaries([], {
      root_aspect: { ref_id: "1" },
      aspects: [{ ref_id: "1" }],
    });
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);
    apiClient.lifePlan.milestoneLoad.mockResolvedValue({
      milestone: { ref_id: "5" },
      tags: [{ ref_id: "t" }],
      note: { ref_id: "n" },
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      rootAspect: { ref_id: "1" },
      milestone: { ref_id: "5" },
      tags: [{ ref_id: "t" }],
      note: { ref_id: "n" },
    });
  });

  it("is not found for a milestone that is not there", async () => {
    withSummaries();
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);
    apiClient.lifePlan.milestoneLoad.mockRejectedValue(makeApiError(404));

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});

describe("the milestone page's action", () => {
  it("saves the milestone", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: {
        intent: "update",
        name: "Graduate",
        aspect: "2",
        date: "2030-06-30",
      },
      calls: "lifePlan.milestoneUpdate",
      with: {
        ref_id: "5",
        name: { should_change: true, value: "Graduate" },
        aspect_ref_id: { should_change: true, value: "2" },
        date: { should_change: true, value: "2030-06-30" },
      },
      to: PATH,
    });
  });
  it("adds a note and stays on the Milestone", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "create-note" },
      calls: "notes.noteCreate",
      with: { owner: "Milestone:std:5", content: [] },
      to: PATH,
    });
  });

  it.each(ARCHIVE_AND_REMOVE_INTENTS)(
    "does %s and goes back to the list",
    async (intent, verb) => {
      await expectPost(page.action, {
        path: PATH,
        params: PARAMS,
        form: { intent },
        calls: `lifePlan.milestone${verb}`,
        with: { ref_id: "5" },
        to: "/app/workspace/apps/life-plan/milestones",
      });
    },
  );
});

describe("the milestone page, shown", () => {
  const TAG = aTag("t", "Focus");

  function show(overrides: object = {}, note: unknown = null) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      pattern: PATTERN,
      loaderData: {
        rootAspect: anAspect("1", "Life", null),
        allAspects: [
          anAspect("1", "Life", null, ["2", "3"]),
          anAspect("2", "Health", "1"),
          anAspect("3", "Work", "1"),
        ],
        milestone: {
          ...aMilestone("5", "Health stuff", "2", "2026-09-01"),
          archived: false,
          ...overrides,
        },
        tags: [TAG],
        note,
        allTags: [TAG],
      },
      action: posts.action,
    });
    return { ...rendered, posts };
  }

  it("saves what it shows", async () => {
    const { user, posts } = show();

    const name = await screen.findByLabelText("Name");
    expect(name).toHaveValue("Health stuff");
    await user.clear(name);
    await user.type(name, "Fresh");
    await user.click(screen.getByRole("button", { name: "Save" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({
        intent: "update",
        name: "Fresh",
        aspect: "2",
        date: "2026-09-01",
        tags: "Focus",
      });
  });

  it("offers a note when there is none", async () => {
    const { user, posts } = show();

    await user.click(
      await screen.findByRole("button", { name: "Create Note" }),
    );

    await expect
      .poll(() => posts.last())
      .toMatchObject({
        intent: "create-note",
      });
  });

  it("shows the note there is", async () => {
    show({}, aNote());

    expect(await screen.findByText(/Walk at dawn/u)).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Create Note" })).toBeNull();
  });

  it("does not change an archived milestone", async () => {
    show({ archived: true });

    expect(await screen.findByLabelText("Name")).toBeDisabled();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find milestone with ID 5!",
    error: "There was an error loading milestone with ID 5! Please try again!",
  });
});
