import { act, screen, waitFor } from "@testing-library/react";
import { useFetcher } from "react-router";
import { afterEach, describe, expect, it } from "vitest";

import { useAutoSave } from "#/core/infra/component/use-auto-save";
import { renderWithProviders } from "#/core/testing/render";

// A field that saves what is typed into it, to an action the test answers.
function Field() {
  const fetcher = useFetcher();
  const autoSave = useAutoSave(fetcher.state, () => {
    void fetcher.submit(
      { text: document.querySelector("input")!.value },
      { method: "post", action: "/save" },
    );
  });
  return (
    <>
      <input aria-label="Text" onChange={() => autoSave.changed()} />
      <p>{autoSave.saving ? "saving" : autoSave.saved ? "saved" : "idle"}</p>
    </>
  );
}

const sent: string[] = [];
let answers: Array<() => void> = [];

function show() {
  return renderWithProviders(<Field />, {
    routes: [
      {
        path: "/save",
        action: async ({ request }) => {
          sent.push((await request.formData()).get("text") as string);
          await new Promise<void>((resolve) => answers.push(resolve));
          return { ok: true };
        },
      },
    ],
  });
}

async function answer() {
  await waitFor(() => expect(answers).toHaveLength(1));
  const next = answers[0];
  answers = [];
  act(() => next());
}

describe("useAutoSave", () => {
  afterEach(() => {
    sent.length = 0;
    answers = [];
  });

  it("is saving until the server answers, then saved for a second", async () => {
    const { user } = show();

    await user.type(await screen.findByLabelText("Text"), "a");
    expect(screen.getByText("saving")).toBeTruthy();
    await waitFor(() => expect(sent).toEqual(["a"]));
    expect(screen.getByText("saving")).toBeTruthy();

    await answer();
    expect(await screen.findByText("saved")).toBeTruthy();
    expect(await screen.findByText("idle", {}, { timeout: 2000 })).toBeTruthy();
  });

  it("sends one save at a time, and the last change last", async () => {
    const { user } = show();
    const field = await screen.findByLabelText("Text");

    await user.type(field, "a");
    await waitFor(() => expect(sent).toEqual(["a"]));
    await user.type(field, "bc");
    // Waits for the first to be back.
    expect(sent).toEqual(["a"]);

    await answer();
    await waitFor(() => expect(sent).toEqual(["a", "abc"]));
    expect(screen.getByText("saving")).toBeTruthy();

    await answer();
    expect(await screen.findByText("saved")).toBeTruthy();
    expect(sent).toEqual(["a", "abc"]);
  });

  it("is not saved when it changed again while the save was away", async () => {
    const { user } = show();
    const field = await screen.findByLabelText("Text");
    await user.type(field, "a");
    await waitFor(() => expect(sent).toHaveLength(1));
    await user.type(field, "b");

    await answer();
    expect(screen.queryByText("saved")).toBeNull();
    expect(screen.getByText("saving")).toBeTruthy();
  });
});
