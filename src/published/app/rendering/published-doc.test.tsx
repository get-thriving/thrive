import type { Doc } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { aNote } from "@jupiter/core/common/sub/notes/testing/note";
import { aTag } from "@jupiter/core/common/sub/tags/testing/tag";
import { renderWithProviders } from "@jupiter/core/testing/render";

import { PublishedDocView } from "~/rendering/published-doc";

// Editor.js needs a real browser.
vi.mock("@jupiter/core/infra/component/block-editor.js", () => ({
  default: () => null,
}));

describe("PublishedDocView", () => {
  it("shows the doc and its tags, to read only", async () => {
    renderWithProviders(
      <PublishedDocView
        doc={{ ref_id: "3", name: "Plan", parent_dir_ref_id: "8" } as Doc}
        note={aNote()}
        tags={[aTag("5", "Work")]}
        location={null}
      />,
    );

    const name = await screen.findByRole("textbox", { name: "Name" });
    expect(name).toHaveValue("Plan");
    expect(name).toBeDisabled();
    expect(screen.getByText("Work")).toBeTruthy();
  });
});
