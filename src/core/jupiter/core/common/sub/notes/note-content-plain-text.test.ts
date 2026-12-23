import type { Note } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  DEFAULT_NOTE_CONTENT_PREVIEW_MAX_CHARS,
  flattenListItemToPlainText,
  noteBlockToPlainText,
  noteContentPreviewPlainText,
} from "#/core/common/sub/notes/note-content-plain-text";
import { NoteContentParser } from "#/core/common/sub/notes/root";

function blocks(raw: unknown[]): Note["content"] {
  return NoteContentParser.parse(raw) as Note["content"];
}

function note(raw: unknown[]): Note {
  return { content: blocks(raw) } as Note;
}

describe("note plain text", () => {
  it("flattens a list with its sub items, leaving blanks out", () => {
    expect(
      flattenListItemToPlainText({
        text: " a ",
        items: [
          { text: "b", items: [{ text: "c", items: [] }] },
          { text: " ", items: [] },
        ],
      }),
    ).toBe("a b c");
  });

  it("reads the text of each kind of block", () => {
    const texts = blocks([
      { kind: "paragraph", correlation_id: "1", text: "para" },
      { kind: "heading", correlation_id: "2", text: "head", level: 1 },
      { kind: "quote", correlation_id: "3", text: "quote" },
      {
        kind: "bulleted-list",
        correlation_id: "4",
        items: [
          { text: "a", items: [] },
          { text: "", items: [] },
          { text: "b", items: [] },
        ],
      },
      {
        kind: "numbered-list",
        correlation_id: "5",
        items: [{ text: "one", items: [] }],
      },
      {
        kind: "checklist",
        correlation_id: "6",
        items: [
          { text: "milk", checked: true },
          { text: " ", checked: false },
          { text: "eggs", checked: false },
        ],
      },
      {
        kind: "table",
        correlation_id: "7",
        with_header: false,
        contents: [["a", " ", "b"], ["", ""], ["c"]],
      },
      { kind: "code", correlation_id: "8", code: "x = 1" },
      { kind: "divider", correlation_id: "9" },
      { kind: "link", correlation_id: "10", url: "https://example.com" },
      {
        kind: "entity-reference",
        correlation_id: "11",
        entity_tag: "Habit",
        ref_id: "3",
      },
    ]).map(noteBlockToPlainText);

    expect(texts).toEqual([
      "para",
      "head",
      "quote",
      "a b",
      "one",
      "milk eggs",
      "a b\nc",
      "x = 1",
      "",
      "https://example.com",
      "Habit 3",
    ]);
  });

  it("previews the first block with text, on one line", () => {
    expect(
      noteContentPreviewPlainText(
        note([
          { kind: "divider", correlation_id: "1" },
          { kind: "paragraph", correlation_id: "2", text: "  " },
          { kind: "paragraph", correlation_id: "3", text: "Hello\n  there" },
          { kind: "paragraph", correlation_id: "4", text: "Not this" },
        ]),
        DEFAULT_NOTE_CONTENT_PREVIEW_MAX_CHARS,
      ),
    ).toBe("Hello there");
  });

  it("cuts a long preview short, with an ellipsis", () => {
    const preview = noteContentPreviewPlainText(
      note([
        { kind: "paragraph", correlation_id: "1", text: "abcde fghij klmno" },
      ]),
      8,
    );

    expect(preview).toBe("abcde f…");
    expect(preview).toHaveLength(8);
    expect(DEFAULT_NOTE_CONTENT_PREVIEW_MAX_CHARS).toBe(200);
  });

  it("has no preview for no note, an empty one, or one with no text", () => {
    expect(noteContentPreviewPlainText(null, 10)).toBeNull();
    expect(noteContentPreviewPlainText(undefined, 10)).toBeNull();
    expect(noteContentPreviewPlainText(note([]), 10)).toBeNull();
    expect(
      noteContentPreviewPlainText(
        note([{ kind: "divider", correlation_id: "1" }]),
        10,
      ),
    ).toBeNull();
  });
});
