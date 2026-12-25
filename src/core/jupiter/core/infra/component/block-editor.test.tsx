import {
  BulletedListBlock,
  ChecklistBlock,
  CodeBlock,
  DividerBlock,
  EntityReferenceBlock,
  HeadingBlock,
  LinkBlock,
  NumberedListBlock,
  ParagraphBlock,
  QuoteBlock,
  TableBlock,
} from "@jupiter/webapi-client";
import { act, render, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import type { OneOfNoteContentBlock } from "#/core/common/sub/notes/root";
import BlockEditor from "#/core/infra/component/block-editor";

// Editor.js draws into the page with layout a test page does not have: a fake
// stands in for it, keeping what it was made with, and saving what it loaded.
const editors = vi.hoisted(
  () =>
    [] as Array<{
      config: {
        autofocus: boolean;
        readOnly: boolean;
        data?: { blocks: unknown[] };
        onReady: () => void;
        onChange: () => Promise<void>;
      };
      readOnly: { isEnabled: boolean; toggle: (to: boolean) => Promise<void> };
      destroy: () => void;
      destroyed: boolean;
    }>,
);

vi.mock("@editorjs/editorjs", () => ({
  default: class {
    config: (typeof editors)[number]["config"];
    readOnly: (typeof editors)[number]["readOnly"];
    destroyed = false;
    isReady = Promise.resolve();
    saver = { save: async () => this.config.data };
    constructor(config: (typeof editors)[number]["config"]) {
      this.config = config;
      const readOnly = {
        isEnabled: config.readOnly,
        toggle: async (to: boolean) => {
          readOnly.isEnabled = to;
        },
      };
      this.readOnly = readOnly;
      editors.push(this as unknown as (typeof editors)[number]);
    }
    destroy() {
      this.destroyed = true;
    }
  },
}));
vi.mock("editorjs-drag-drop", () => ({ default: class {} }));
vi.mock("@calumk/editorjs-codecup", () => ({ default: class {} }));
vi.mock("@editorjs/checklist", () => ({ default: class {} }));
vi.mock("@editorjs/delimiter", () => ({ default: class {} }));
vi.mock("@editorjs/header", () => ({ default: class {} }));
vi.mock("@editorjs/nested-list", () => ({ default: class {} }));
vi.mock("@editorjs/quote", () => ({ default: class {} }));
vi.mock("@editorjs/table", () => ({ default: class {} }));

// Every kind of block a note can have and the editor can draw.
const CONTENT = [
  { kind: ParagraphBlock.kind.PARAGRAPH, correlation_id: "p", text: "Hello" },
  {
    kind: HeadingBlock.kind.HEADING,
    correlation_id: "h",
    text: "Plans",
    level: 2,
  },
  {
    kind: BulletedListBlock.kind.BULLETED_LIST,
    correlation_id: "b",
    items: [{ text: "one", items: [{ text: "one.a", items: [] }] }],
  },
  {
    kind: NumberedListBlock.kind.NUMBERED_LIST,
    correlation_id: "n",
    items: [{ text: "first", items: [] }],
  },
  {
    kind: ChecklistBlock.kind.CHECKLIST,
    correlation_id: "c",
    items: [{ text: "milk", checked: true }],
  },
  {
    kind: TableBlock.kind.TABLE,
    correlation_id: "t",
    with_header: true,
    contents: [
      ["a", "b"],
      ["1", "2"],
    ],
  },
  {
    kind: CodeBlock.kind.CODE,
    correlation_id: "k",
    code: "print(1)",
    language: "python",
    show_line_numbers: true,
  },
  { kind: QuoteBlock.kind.QUOTE, correlation_id: "q", text: "Be well" },
  { kind: DividerBlock.kind.DIVIDER, correlation_id: "d" },
] as unknown as OneOfNoteContentBlock[];

async function started() {
  await waitFor(() => expect(editors).toHaveLength(1));
  const editor = editors[0];
  act(() => editor.config.onReady());
  return editor;
}

describe("BlockEditor", () => {
  afterEach(() => {
    editors.length = 0;
  });

  it("gives back what it was given, block for block, on a change", async () => {
    const onChange = vi.fn();
    const { container } = render(
      <BlockEditor
        editorSlug="note-1"
        autofocus
        initialContent={CONTENT}
        inputsEnabled
        onChange={onChange}
      />,
    );

    const editor = await started();
    expect(container.querySelector("#editorjs-note-1")).toHaveAttribute(
      "data-editor-ready",
      "true",
    );
    expect(editor.config.autofocus).toBe(true);
    expect(editor.config.readOnly).toBe(false);

    await act(async () => {
      await editor.config.onChange();
    });
    expect(onChange).toHaveBeenCalledWith(CONTENT);
  });

  it("does not take the focus from somewhere else on the page", async () => {
    const field = document.createElement("input");
    document.body.appendChild(field);
    field.focus();
    render(
      <BlockEditor
        editorSlug="note-1"
        autofocus
        initialContent={[]}
        inputsEnabled
      />,
    );

    expect((await started()).config.autofocus).toBe(false);
    field.remove();
  });

  it("is read only while inputs are off", async () => {
    const { rerender } = render(
      <BlockEditor
        editorSlug="note-1"
        autofocus={false}
        initialContent={[]}
        inputsEnabled={false}
      />,
    );
    const editor = await started();
    expect(editor.readOnly.isEnabled).toBe(true);

    rerender(
      <BlockEditor
        editorSlug="note-1"
        autofocus={false}
        initialContent={[]}
        inputsEnabled
      />,
    );
    await waitFor(() => expect(editor.readOnly.isEnabled).toBe(false));
  });

  it("is let go of when it leaves the page", async () => {
    const { unmount } = render(
      <BlockEditor
        editorSlug="note-1"
        autofocus={false}
        initialContent={[]}
        inputsEnabled
      />,
    );
    const editor = await started();

    unmount();
    await waitFor(() => expect(editor.destroyed).toBe(true));
  });

  it("draws the blocks it has no kind for as paragraphs", async () => {
    const onChange = vi.fn();
    render(
      <BlockEditor
        editorSlug="note-1"
        autofocus={false}
        initialContent={
          [
            {
              kind: LinkBlock.kind.LINK,
              correlation_id: "l",
              url: "https://example.com/?a=1&b=<2>",
            },
            {
              kind: EntityReferenceBlock.kind.ENTITY_REFERENCE,
              correlation_id: "e",
              entity_tag: "Habit",
              ref_id: "3",
            },
          ] as unknown as OneOfNoteContentBlock[]
        }
        inputsEnabled
        onChange={onChange}
      />,
    );

    const editor = await started();
    await act(async () => {
      await editor.config.onChange();
    });
    expect(onChange).toHaveBeenCalledWith([
      {
        kind: ParagraphBlock.kind.PARAGRAPH,
        correlation_id: "l",
        text: '<a href="https://example.com/?a=1&amp;b=&lt;2&gt;">https://example.com/?a=1&amp;b=&lt;2&gt;</a>',
      },
      {
        kind: ParagraphBlock.kind.PARAGRAPH,
        correlation_id: "e",
        text: "Habit 3",
      },
    ]);
  });
});
