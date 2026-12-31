import type { Doc, Note } from "@jupiter/webapi-client";
import { act, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { DocEditor } from "#/core/apps/docs/component/editor";
import { aNote } from "#/core/common/sub/notes/testing/note";
import { aFieldError, noErrorSomeData } from "#/core/infra/action-result";
import type { BlockEditorProps } from "#/core/infra/component/block-editor";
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

type Form = Record<string, string>;

function decode(content: string): unknown {
  return JSON.parse(Buffer.from(content, "base64").toString("utf-8"));
}

// The doc routes, whose saves are held until the test lets them go.
function docRoutes(options: { failWith?: string } = {}) {
  const created: Form[] = [];
  const updated: Form[] = [];
  const pending: Array<() => void> = [];
  async function held(request: Request, into: Form[]) {
    const form = Object.fromEntries(
      (await request.formData()).entries(),
    ) as Form;
    into.push(form);
    await new Promise<void>((resolve) => pending.push(resolve));
  }
  return {
    created,
    updated,
    release: () => act(() => pending.shift()!()),
    routes: [
      {
        path: "/app/workspace/apps/docs/create-action",
        action: async ({ request }: { request: Request }) => {
          await held(request, created);
          if (options.failWith) {
            return aFieldError("/name", options.failWith);
          }
          return noErrorSomeData({
            new_doc: { ref_id: "30" },
            new_note: { ref_id: "31" },
          });
        },
      },
      {
        path: "/app/workspace/apps/docs/update-action",
        action: async ({ request }: { request: Request }) => {
          await held(request, updated);
          return { theType: "no-error-no-data" };
        },
      },
    ],
  };
}

describe("DocEditor", () => {
  it("creates the doc on the first change, and updates it after", async () => {
    const server = docRoutes();
    const { user } = renderWithProviders(
      <DocEditor inputsEnabled parentDirRefId="8" />,
      { routes: server.routes },
    );

    await user.type(await screen.findByRole("textbox", { name: "Name" }), "P");
    await waitFor(() => expect(server.created).toHaveLength(1));
    expect(server.created[0]).toEqual(
      expect.objectContaining({ name: "P", parentDirRefId: "8" }),
    );
    expect(server.created[0].idempotencyKey).toBeTruthy();
    expect(decode(server.created[0].content)).toEqual([]);

    // More is typed while the doc is being made: it waits, and then goes to
    // the doc that was made, not into a second one.
    await user.type(screen.getByRole("textbox", { name: "Name" }), "lan");
    await user.click(screen.getByRole("button", { name: "type" }));
    server.release();
    await waitFor(() => expect(server.updated).toHaveLength(1));
    server.release();

    expect(server.created).toHaveLength(1);
    expect(server.updated[0]).toEqual(
      expect.objectContaining({ docId: "30", noteId: "31", name: "Plan" }),
    );
    expect(decode(server.updated[0].content)).toEqual([
      expect.objectContaining({ text: "typed 1" }),
    ]);
  });

  it("updates a doc that is there, and names one with no name", async () => {
    const server = docRoutes();
    const { user } = renderWithProviders(
      <DocEditor
        initialDoc={{ ref_id: "3", name: "Plan" } as Doc}
        initialNote={aNote() as Note}
        inputsEnabled
        parentDirRefId="8"
      />,
      { routes: server.routes },
    );

    const name = await screen.findByRole("textbox", { name: "Name" });
    expect(name).toHaveValue("Plan");
    await user.clear(name);
    await waitFor(() => expect(server.updated).toHaveLength(1));
    server.release();

    expect(server.created).toHaveLength(0);
    expect(server.updated[0]).toEqual(
      expect.objectContaining({ docId: "3", noteId: "7", name: "Untitled" }),
    );
  });

  it("says what was wrong with a save", async () => {
    const server = docRoutes({ failWith: "Too long" });
    const { user } = renderWithProviders(
      <DocEditor inputsEnabled parentDirRefId="8" />,
      { routes: server.routes },
    );

    await user.type(await screen.findByRole("textbox", { name: "Name" }), "P");
    await waitFor(() => expect(server.created).toHaveLength(1));
    server.release();

    expect(await screen.findByText("Too long")).toBeTruthy();
  });

  it("is read only when inputs are off", async () => {
    renderWithProviders(
      <DocEditor
        initialDoc={{ ref_id: "3", name: "Plan" } as Doc}
        initialNote={aNote() as Note}
        inputsEnabled={false}
        parentDirRefId="8"
      />,
    );

    expect(await screen.findByRole("textbox", { name: "Name" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "type" })).toBeDisabled();
  });
});
