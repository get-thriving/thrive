import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { NamedEntityTag } from "@jupiter/webapi-client";

import { NoteOwnerTypeChip } from "#/core/common/sub/notes/component/note-owner-type-chip";
import { noteStdOwner } from "#/core/common/sub/notes/note-std-owner";
import { renderWithProviders } from "#/core/testing/render";

describe("NoteOwnerTypeChip", () => {
  it("names the kind of entity a note hangs off", async () => {
    renderWithProviders(
      <NoteOwnerTypeChip owner={noteStdOwner(NamedEntityTag.BIG_PLAN, "3")} />,
    );

    expect(await screen.findByText("Big Plan")).toBeTruthy();
  });
});
