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
import { anAspect } from "#/core/apps/life_plan/testing/life-plan";
import * as page from "#/core/apps/life_plan/routes/life-plan/aspects/$id";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/life-plan/aspects/5";
const PATTERN = "/app/workspace/apps/life-plan/aspects/:id";
const PARAMS = { id: "5" };

describe("the aspect page's loader", () => {
  it("loads the aspect, its note and tags", async () => {
    withSummaries([], {
      root_aspect: { ref_id: "1" },
      aspects: [{ ref_id: "1" }],
    });
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);
    apiClient.lifePlan.aspectLoad.mockResolvedValue({
      aspect: { ref_id: "5" },
      tags: [{ ref_id: "t" }],
      note: { ref_id: "n" },
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      rootAspect: { ref_id: "1" },
      aspect: { ref_id: "5" },
      tags: [{ ref_id: "t" }],
      note: { ref_id: "n" },
    });
  });

  it("is not found for a aspect that is not there", async () => {
    withSummaries();
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);
    apiClient.lifePlan.aspectLoad.mockRejectedValue(makeApiError(404));

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});

describe("the aspect page's action", () => {
  it("renames the aspect and moves it under another", async () => {
    apiClient.lifePlan.aspectLoad.mockResolvedValue({
      aspect: { ref_id: "5", parent_aspect_ref_id: "1" },
    } as never);

    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "update", name: "Health", parentAspectRefId: "2" },
      calls: "lifePlan.aspectUpdate",
      with: {
        ref_id: "5",
        name: { should_change: true, value: "Health" },
        parent_aspect_ref_id: { should_change: true, value: "2" },
      },
      to: PATH,
    });
  });

  it("leaves it where it is when the parent is the same", async () => {
    apiClient.lifePlan.aspectLoad.mockResolvedValue({
      aspect: { ref_id: "5", parent_aspect_ref_id: "1" },
    } as never);

    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "update", name: "Health", parentAspectRefId: "1" },
      calls: "lifePlan.aspectUpdate",
      with: expect.objectContaining({
        parent_aspect_ref_id: { should_change: false, value: "1" },
      }),
      to: PATH,
    });
  });

  it("adds a note and stays on the Aspect", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "create-note" },
      calls: "notes.noteCreate",
      with: { owner: "Aspect:std:5", content: [] },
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
        calls: `lifePlan.aspect${verb}`,
        with: { ref_id: "5" },
        to: "/app/workspace/apps/life-plan/aspects",
      });
    },
  );
});

describe("the aspect page, shown", () => {
  const TAG = aTag("t", "Focus");

  function show(overrides: object = {}, note: unknown = null) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      pattern: PATTERN,
      loaderData: {
        rootAspect: anAspect("1", "Life", null),
        allAspects: [
          ...[
            anAspect("1", "Life", null, ["2", "3"]),
            anAspect("2", "Health", "1"),
            anAspect("3", "Work", "1"),
          ],
          anAspect("5", "Health stuff", "1"),
        ],
        aspect: {
          ...anAspect("5", "Health stuff", "1"),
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
        parentAspectRefId: "1",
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

  it("does not change an archived aspect", async () => {
    show({ archived: true });

    expect(await screen.findByLabelText("Name")).toBeDisabled();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find aspect with ID 5!",
    error: "There was an error loading aspect with ID 5! Please try again!",
  });
});
