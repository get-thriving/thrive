import { act, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import type { BlockEditorProps } from "#/core/infra/component/block-editor";
import { EntityNoteEditor } from "#/core/infra/component/entity-note-editor";
import { aNote } from "#/core/common/sub/notes/testing/note";
import { renderWithProviders } from "#/core/testing/render";

// The editor itself is Editor.js, which needs a real browser: here it is a
// button that types a paragraph.
vi.mock("#/core/infra/component/block-editor.js", () => ({
  default: (props: BlockEditorProps) => {
    let typed = 0;
    return (
      <button
        disabled={!props.inputsEnabled}
        onClick={() =>
          props.onChange?.([
            ...props.initialContent,
            {
              correlation_id: `t${++typed}`,
              kind: "paragraph",
              text: `typed ${typed}`,
            } as (typeof props.initialContent)[number],
          ])
        }
      >
        type
      </button>
    );
  },
}));

function decode(content: string): unknown {
  return JSON.parse(Buffer.from(content, "base64").toString("utf-8"));
}

describe("EntityNoteEditor", () => {
  it("saves what is typed into the note, and says so", async () => {
    const saved: Array<{ id: string; content: unknown }> = [];
    let release = () => {};
    const { user } = renderWithProviders(
      <EntityNoteEditor initialNote={aNote()} inputsEnabled />,
      {
        routes: [
          {
            path: "/app/workspace/core/notes/update",
            action: async ({ request }) => {
              const form = await request.formData();
              saved.push({
                id: form.get("id") as string,
                content: decode(form.get("content") as string),
              });
              await new Promise<void>((resolve) => {
                release = resolve;
              });
              return { theType: "no-error-no-data" };
            },
          },
        ],
      },
    );

    await user.click(await screen.findByRole("button", { name: "type" }));
    await waitFor(() => expect(saved).toHaveLength(1));
    // Not saved while the server has not said so.
    expect(screen.getByText("Saving...")).toBeTruthy();
    expect(screen.queryByText("Saved!")).toBeNull();
    expect(saved[0].id).toBe("7");
    expect(saved[0].content).toEqual([
      expect.objectContaining({ text: "Walk at dawn" }),
      expect.objectContaining({ text: "typed 1" }),
    ]);

    act(() => release());
    expect(await screen.findByText("Saved!")).toBeTruthy();
    expect(screen.queryByText("Saving...")).toBeNull();
  });

  it("is read only for an archived note", async () => {
    renderWithProviders(
      <EntityNoteEditor
        initialNote={aNote({ archived: true })}
        inputsEnabled
      />,
    );

    expect(await screen.findByRole("button", { name: "type" })).toBeDisabled();
  });
});
