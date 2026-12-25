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
import {
  aChapter,
  aLifePlan,
  anAspect,
} from "#/core/apps/life_plan/testing/life-plan";
import * as page from "#/core/apps/life_plan/routes/life-plan/chapters/$id";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/life-plan/chapters/5";
const PATTERN = "/app/workspace/apps/life-plan/chapters/:id";
const PARAMS = { id: "5" };

describe("the chapter page's loader", () => {
  it("loads the chapter, its note and tags", async () => {
    withSummaries([], {
      root_aspect: { ref_id: "1" },
      aspects: [{ ref_id: "1" }],
    });
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);
    apiClient.lifePlan.chapterLoad.mockResolvedValue({
      chapter: { ref_id: "5" },
      tags: [{ ref_id: "t" }],
      note: { ref_id: "n" },
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      rootAspect: { ref_id: "1" },
      chapter: { ref_id: "5" },
      tags: [{ ref_id: "t" }],
      note: { ref_id: "n" },
    });
  });

  it("is not found for a chapter that is not there", async () => {
    withSummaries();
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);
    apiClient.lifePlan.chapterLoad.mockRejectedValue(makeApiError(404));

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});

describe("the chapter page's action", () => {
  it("saves the chapter", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: {
        intent: "update",
        name: "University",
        aspect: "2",
        startDate: "2026-09-01",
        endDate: "2030-06-30",
      },
      calls: "lifePlan.chapterUpdate",
      with: {
        ref_id: "5",
        name: { should_change: true, value: "University" },
        aspect_ref_id: { should_change: true, value: "2" },
        start_date: { should_change: true, value: "2026-09-01" },
        end_date: { should_change: true, value: "2030-06-30" },
      },
      to: PATH,
    });
  });
  it("adds a note and stays on the Chapter", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "create-note" },
      calls: "notes.noteCreate",
      with: { owner: "Chapter:std:5", content: [] },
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
        calls: `lifePlan.chapter${verb}`,
        with: { ref_id: "5" },
        to: "/app/workspace/apps/life-plan/chapters",
      });
    },
  );
});

describe("the chapter page, shown", () => {
  const TAG = aTag("t", "Focus");

  function show(overrides: object = {}, note: unknown = null) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      pattern: PATTERN,
      loaderData: {
        lifePlan: aLifePlan(),
        allMilestones: [],
        rootAspect: anAspect("1", "Life", null),
        allAspects: [
          anAspect("1", "Life", null, ["2", "3"]),
          anAspect("2", "Health", "1"),
          anAspect("3", "Work", "1"),
        ],
        chapter: {
          ...aChapter(
            "5",
            "Health stuff",
            "2",
            "absolute-year 2020",
            "present",
          ),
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

  it("does not change an archived chapter", async () => {
    show({ archived: true });

    expect(await screen.findByLabelText("Name")).toBeDisabled();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find chapter with ID 5!",
    error: "There was an error loading chapter with ID 5! Please try again!",
  });
});
