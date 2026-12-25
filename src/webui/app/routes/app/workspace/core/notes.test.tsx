import { screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { noteStdOwner } from "@jupiter/core/common/sub/notes/note-std-owner";
import { aNote } from "@jupiter/core/common/sub/notes/testing/note";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import { itExplainsLoadErrors } from "@jupiter/core/testing/route-page";
import { NamedEntityTag } from "@jupiter/webapi-client";

import * as page from "~/routes/app/workspace/core/notes";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

describe("the notes list", () => {
  it("loads the notes and the kinds of entity a note can hang off", async () => {
    apiClient.notes.noteFind.mockResolvedValue({
      notes: [{ ref_id: "n" }],
    } as never);
    apiClient.notes.noteLoadSettings.mockResolvedValue({
      allowed_note_owner_entity_types: [
        NamedEntityTag.DOC,
        NamedEntityTag.CHORE,
      ],
    } as never);

    expect(await page.loader(loaderArgs("/app/workspace/core/notes"))).toEqual({
      notes: [{ ref_id: "n" }],
      noteOwnerFilterTags: [NamedEntityTag.DOC, NamedEntityTag.CHORE],
    });
    expect(apiClient.notes.noteFind).toHaveBeenCalledWith(
      expect.objectContaining({ allow_archived: false }),
    );
  });
});

describe("the notes list, shown", () => {
  function showNotes(notes: unknown[]) {
    return renderRoute(page, {
      path: "/app/workspace/core/notes",
      loaderData: {
        notes,
        noteOwnerFilterTags: [NamedEntityTag.HABIT, NamedEntityTag.BIG_PLAN],
      },
    });
  }

  const NOTES = [
    aNote({ ref_id: "1", name: "Walk" }),
    aNote({
      ref_id: "2",
      name: "Launch",
      owner: noteStdOwner(NamedEntityTag.BIG_PLAN, "4"),
    }),
    aNote({ ref_id: "3", name: "Run" }),
    aNote({ ref_id: "4", name: "Ask" }),
  ];

  it("lists the notes by what they hang off, then by name", async () => {
    showNotes(NOTES);

    const links = await screen.findAllByRole("link", {
      name: /^(Walk|Launch|Run|Ask)/u,
    });
    expect(links.map((link) => link.getAttribute("href"))).toEqual([
      "/app/workspace/core/notes/2",
      "/app/workspace/core/notes/4",
      "/app/workspace/core/notes/3",
      "/app/workspace/core/notes/1",
    ]);
  });

  it("shows only the notes on the kinds of entity picked", async () => {
    const { user } = showNotes(NOTES);

    await user.click(
      await screen.findByRole("combobox", { name: "Owner type" }),
    );
    await user.click(
      within(screen.getByRole("listbox")).getByRole("option", {
        name: /Big Plan/u,
      }),
    );

    await expect
      .poll(() => screen.queryAllByRole("link", { name: /^(Walk|Run|Ask)/u }))
      .toHaveLength(0);
    expect(screen.getByRole("link", { name: /^Launch/u })).toBeTruthy();
  });

  it("says when there are none", async () => {
    showNotes([]);

    expect(await screen.findByText("No Notes")).toBeTruthy();
  });

  itExplainsLoadErrors(page, {
    path: "/app/workspace/core/notes",
    error: "There was an error loading the notes! Please try again!",
  });
});
