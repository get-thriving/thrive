import type { Note, Vision } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { VisionSnippet } from "#/core/apps/life_plan/sub/visions/components/snippet";
import { aNote } from "#/core/common/sub/notes/testing/note";
import { renderWithProviders } from "#/core/testing/render";

const VISION = { ref_id: "4", name: "Vision" } as Vision;

function noteOf(...content: Array<Record<string, unknown>>): Note {
  return aNote({ content: content as unknown as Note["content"] });
}

function createLink(): HTMLElement | null {
  return screen.queryByRole("link", { name: "Create Vision" });
}

describe("VisionSnippet", () => {
  it("asks for a vision when there is none", async () => {
    renderWithProviders(<VisionSnippet />);

    expect(
      await screen.findByText("You need to create a vision first."),
    ).toBeTruthy();
    expect(createLink()!.getAttribute("href")).toBe(
      "/app/workspace/apps/life-plan/visions/new-draft",
    );
    expect(document.getElementById("vision-snippet-empty")).toBeTruthy();
  });

  it.each([
    ["paragraph", { kind: "paragraph", text: "Live <b>well</b>,\n  and long" }],
    ["heading", { kind: "heading", text: "Live well, and long", level: 1 }],
    ["quote", { kind: "quote", text: "Live well, and long" }],
    [
      "list",
      {
        kind: "bulleted-list",
        items: [{ text: "Live well, and long", items: [] }],
      },
    ],
    [
      "numbered list",
      {
        kind: "numbered-list",
        items: [{ text: "Live well, and long", items: [] }],
      },
    ],
    [
      "checklist",
      {
        kind: "checklist",
        items: [{ text: "Live well, and long", checked: false }],
      },
    ],
  ])(
    "shows the first line of a vision that starts with a %s",
    async (_, block) => {
      renderWithProviders(
        <VisionSnippet vision={VISION} note={noteOf(block)} />,
      );

      expect(await screen.findByText(/Live well, and long/u)).toBeTruthy();
      expect(createLink()).toBeNull();
      expect(document.getElementById("vision-snippet-4")).toBeTruthy();
    },
  );

  it.each([
    [
      { kind: "bulleted-list", items: [] },
      "This vision starts with an empty list.",
    ],
    [
      { kind: "numbered-list", items: [] },
      "This vision starts with an empty list.",
    ],
    [
      { kind: "checklist", items: [] },
      "This vision starts with an empty checklist.",
    ],
    [
      { kind: "table", with_header: false, contents: [] },
      "A vision can't start with a table.",
    ],
    [{ kind: "code", code: "x" }, "A vision can't start with a code block."],
    [{ kind: "divider" }, "A vision can't start with a divider."],
    [
      { kind: "link", url: "https://example.com" },
      "A vision can't start with a link.",
    ],
    [
      { kind: "entity-reference" },
      "A vision can't start with an entity reference.",
    ],
    [
      { kind: "something-new" },
      "This vision starts with an unsupported element.",
    ],
  ])(
    "says what is wrong with a vision that starts with a %o",
    async (block, message) => {
      renderWithProviders(
        <VisionSnippet vision={VISION} note={noteOf(block)} />,
      );

      expect(await screen.findByText(message)).toBeTruthy();
      expect(createLink()).toBeTruthy();
    },
  );
});
