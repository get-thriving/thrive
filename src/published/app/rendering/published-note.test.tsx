import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { aNote } from "@jupiter/core/common/sub/notes/testing/note";
import { renderWithProviders } from "@jupiter/core/testing/render";

import { PublishedNote } from "~/rendering/published-note";

describe("PublishedNote", () => {
  it("says there is no note when the owner did not write one", () => {
    renderWithProviders(<PublishedNote note={null} />);

    expect(screen.getByText("Note")).toBeTruthy();
    expect(screen.getByText("No note.")).toBeTruthy();
  });

  it("shows the note, to read only", () => {
    renderWithProviders(<PublishedNote note={aNote()} />);

    expect(screen.getByText("Note")).toBeTruthy();
    expect(screen.queryByText("No note.")).toBeNull();
  });
});
