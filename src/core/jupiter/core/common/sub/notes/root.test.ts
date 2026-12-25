import {
  CodeBlock,
  EntityReferenceBlock,
  NamedEntityTag,
  ParagraphBlock,
} from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { NoteContentParser } from "#/core/common/sub/notes/root";

describe("NoteContentParser", () => {
  it("reads every kind of block a note may hold", () => {
    const blocks = NoteContentParser.parse([
      { kind: "paragraph", correlation_id: "1", text: "Hello" },
      { kind: "heading", correlation_id: "2", text: "Title", level: 2 },
      {
        kind: "bulleted-list",
        correlation_id: "3",
        items: [{ text: "a", items: [{ text: "a.1", items: [] }] }],
      },
      { kind: "numbered-list", correlation_id: "4", items: [] },
      {
        kind: "checklist",
        correlation_id: "5",
        items: [{ text: "milk", checked: true }],
      },
      {
        kind: "table",
        correlation_id: "6",
        with_header: true,
        contents: [["a", "b"]],
      },
      { kind: "code", correlation_id: "7", code: "x = 1", language: "python" },
      { kind: "quote", correlation_id: "8", text: "So it goes" },
      { kind: "divider", correlation_id: "9" },
      { kind: "link", correlation_id: "10", url: "https://example.com" },
      {
        kind: "entity-reference",
        correlation_id: "11",
        entity_tag: "Habit",
        ref_id: "3",
      },
    ]);

    expect(blocks.map((block) => block.kind)).toEqual([
      "paragraph",
      "heading",
      "bulleted-list",
      "numbered-list",
      "checklist",
      "table",
      "code",
      "quote",
      "divider",
      "link",
      "entity-reference",
    ]);
    expect(blocks[0]).toEqual({
      kind: ParagraphBlock.kind.PARAGRAPH,
      correlation_id: "1",
      text: "Hello",
    });
    expect(blocks[6]).toMatchObject({
      kind: CodeBlock.kind.CODE,
      code: "x = 1",
    });
    expect(blocks[10]).toMatchObject({
      kind: EntityReferenceBlock.kind.ENTITY_REFERENCE,
      entity_tag: NamedEntityTag.HABIT,
    });
  });

  it("refuses a block it does not know or one that is missing a part", () => {
    expect(() =>
      NoteContentParser.parse([{ kind: "video", correlation_id: "1" }]),
    ).toThrow();
    expect(() =>
      NoteContentParser.parse([{ kind: "paragraph", correlation_id: "1" }]),
    ).toThrow();
    expect(() =>
      NoteContentParser.parse([
        {
          kind: "entity-reference",
          correlation_id: "1",
          entity_tag: "Spaceship",
          ref_id: "1",
        },
      ]),
    ).toThrow();
  });
});
