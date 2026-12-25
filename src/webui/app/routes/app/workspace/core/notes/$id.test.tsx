import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { aNote } from "@jupiter/core/common/sub/notes/testing/note";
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
import {
  ARCHIVE_AND_REMOVE_INTENTS,
  expectPost,
} from "@jupiter/core/testing/route-cases";

import * as page from "~/routes/app/workspace/core/notes/$id";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/core/notes/n";
const PARAMS = { id: "n" };

describe("the note page", () => {
  it("loads the note and what it hangs off", async () => {
    apiClient.notes.noteLoad.mockResolvedValue({
      note: { ref_id: "n" },
      owner: { ref_id: "7" },
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toEqual({
      note: { ref_id: "n" },
      owner: { ref_id: "7" },
    });
    expect(apiClient.notes.noteLoad).toHaveBeenCalledWith({
      ref_id: "n",
      allow_archived: true,
    });
  });

  it("is not found for a note that is not there", async () => {
    apiClient.notes.noteLoad.mockRejectedValue(makeApiError(404));

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it.each(ARCHIVE_AND_REMOVE_INTENTS)(
    "does %s and goes back to the notes",
    async (intent, verb) => {
      await expectPost(page.action, {
        path: PATH,
        params: PARAMS,
        form: { intent },
        calls: `notes.note${verb}`,
        with: { ref_id: "n" },
        to: "/app/workspace/core/notes",
      });
    },
  );

  it("shows what the WebAPI refused", async () => {
    apiClient.notes.noteArchive.mockRejectedValue(
      makeApiError(409, validationErrorBody("body", "Already archived")),
    );

    expect(
      await page.action(actionArgs(PATH, { intent: "archive" }, PARAMS)),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});

describe("the note page, shown", () => {
  function showNote(ownerId: string, archived = false) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      pattern: "/app/workspace/core/notes/:id",
      loaderData: {
        note: aNote({ ref_id: "n", name: "Walk", archived }),
        owner: { ref_id: ownerId },
      },
      action: posts.action,
    });
    return { posts, ...rendered };
  }

  it("shows the note and links to what it hangs off", async () => {
    showNote("1");

    expect(await screen.findByText("Walk at dawn")).toBeTruthy();
    expect(screen.getByRole("link", { name: /Walk/u })).toHaveAttribute(
      "href",
      "/app/workspace/apps/habits/habits/3",
    );
  });

  it("archives a note of one's own, once asked to confirm", async () => {
    const { posts, user } = showNote("1");

    await user.click(await screen.findByRole("button", { name: "Menu" }));
    await user.click(screen.getByRole("menuitem", { name: /Archive…/u }));
    await user.click(await screen.findByRole("button", { name: /Yes/u }));

    await expect.poll(() => posts.last()).toMatchObject({ intent: "archive" });
  });

  it("offers nothing for someone else's note", async () => {
    const { user } = showNote("2");

    await user.click(await screen.findByRole("button", { name: "Menu" }));
    expect(await screen.findAllByRole("menuitem")).not.toHaveLength(0);
    expect(screen.queryByRole("menuitem", { name: /Archive…/u })).toBeNull();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: "/app/workspace/core/notes/:id",
    notFound: "Could not find note #n!",
    error: "There was an error loading note #n! Please try again!",
  });
});
