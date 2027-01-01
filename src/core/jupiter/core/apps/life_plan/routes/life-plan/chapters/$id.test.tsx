import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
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
import {
  anInitiative,
  anInitiativeFound,
} from "#/core/apps/initiatives/testing/initiative";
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
    apiClient.initiatives.initiativeFind.mockResolvedValue({
      entries: [{ initiative: { ref_id: "4" } }],
    } as never);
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
      initiatives: [{ initiative: { ref_id: "4" } }],
    });
    expect(apiClient.initiatives.initiativeFind).toHaveBeenCalledWith(
      expect.objectContaining({ filter_chapter_ref_ids: ["5"] }),
    );
  });

  it("is not found for a chapter that is not there", async () => {
    withSummaries();
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);
    apiClient.initiatives.initiativeFind.mockResolvedValue({
      entries: [{ initiative: { ref_id: "4" } }],
    } as never);
    apiClient.lifePlan.chapterLoad.mockRejectedValue(makeApiError(404));

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});

describe("the chapter page's action", () => {
  it.each([
    [
      { row: "name", name: "Health" },
      {
        name: { should_change: true, value: "Health" },
        aspect_ref_id: { should_change: false },
        start_date: { should_change: false },
        end_date: { should_change: false },
      },
    ],
    [
      { row: "aspect", aspect: "3" },
      {
        name: { should_change: false },
        aspect_ref_id: { should_change: true, value: "3" },
        start_date: { should_change: false },
        end_date: { should_change: false },
      },
    ],
    [
      { row: "dates", startDate: "absolute-year 2020", endDate: "present" },
      {
        name: { should_change: false },
        aspect_ref_id: { should_change: false },
        start_date: { should_change: true, value: "absolute-year 2020" },
        end_date: { should_change: true, value: "present" },
      },
    ],
  ])("saves the row %o alone, and stays", async (row, changes) => {
    apiClient.lifePlan.chapterUpdate.mockResolvedValue({} as never);

    const result = await page.action(
      actionArgs(PATH, { intent: "row", ...row }, PARAMS),
    );

    expect(apiClient.lifePlan.chapterUpdate).toHaveBeenCalledWith({
      ref_id: "5",
      ...changes,
    });
    expect(result).toEqual({ theType: "no-error-no-data" });
  });

  it("says what the WebAPI refused about a row", async () => {
    apiClient.lifePlan.chapterUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(
      await page.action(
        actionArgs(PATH, { intent: "row", row: "name", name: "x" }, PARAMS),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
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
        initiatives: [anInitiativeFound(anInitiative("1", "Year of health"))],
        allTags: [TAG],
      },
      action: posts.action,
    });
    return { ...rendered, posts };
  }

  it("saves its name as a row, with no Save", async () => {
    const { user, posts } = show();

    const name = await screen.findByRole("textbox", { name: "Name" });
    expect(name).toHaveValue("Health stuff");
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
    await user.clear(name);
    await user.type(name, "Fresh{Enter}");

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "name", name: "Fresh" });
  });

  it("holds an empty name", async () => {
    const { user, posts } = show();

    await user.clear(await screen.findByRole("textbox", { name: "Name" }));
    await user.keyboard("{Enter}");

    await expect
      .poll(() =>
        document
          .querySelector("[data-inline-row='name']")
          ?.getAttribute("data-inline-state"),
      )
      .toBe("held");
    expect(posts.all).toHaveLength(0);
  });

  it("moves it to another aspect, as its row", async () => {
    const { user, posts } = show();

    await user.click(await screen.findByRole("combobox", { name: "Aspect" }));
    await user.click(await screen.findByRole("option", { name: /Work/u }));

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "aspect", aspect: "3" });
  });

  it("saves the start and the end together, as one row", async () => {
    const { user, posts } = show();

    await user.click(
      (await screen.findAllByRole("button", { name: "Present" }))[0]!,
    );

    await expect
      .poll(() => posts.last(), { timeout: 3000 })
      .toEqual({
        intent: "row",
        row: "dates",
        startDate: "present",
        endDate: "present",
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

    expect(await screen.findByRole("textbox", { name: "Name" })).toBeDisabled();
  });

  it("lists its initiatives, and can have a new one", async () => {
    show();

    expect(
      await screen.findByRole("link", { name: /Year of health/u }),
    ).toHaveAttribute("href", "/app/workspace/apps/initiatives/1");
    expect(
      screen.getByRole("link", { name: "New Initiative" }),
    ).toHaveAttribute(
      "href",
      "/app/workspace/apps/initiatives/new?aspect=2&chapter=5",
    );
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find chapter with ID 5!",
    error: "There was an error loading chapter with ID 5! Please try again!",
  });
});
