import { act, renderHook, screen, waitFor } from "@testing-library/react";
import type { Fetcher } from "react-router";
import { useFetcher } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";

import { useAutoSave } from "#/core/infra/component/use-auto-save";
import { renderWithProviders } from "#/core/testing/render";

// A field that saves what is typed into it, to an action the test answers.
function Field() {
  const fetcher = useFetcher();
  const autoSave = useAutoSave(fetcher.state, () =>
    fetcher.submit(
      { text: document.querySelector("input")!.value },
      { method: "post", action: "/save" },
    ),
  );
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

// The hook alone, with the fetcher's state as the page shows it up to the test.
function hook(initialProps: Fetcher["state"]) {
  const back: Array<() => void> = [];
  const save = vi.fn(() => new Promise<void>((resolve) => back.push(resolve)));
  const { result, rerender } = renderHook(
    (state: Fetcher["state"]) => useAutoSave(state, save),
    { initialProps },
  );
  return {
    result,
    rerender,
    save,
    answer: () => act(async () => back.shift()!()),
  };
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

  // A quick answer: React goes from idle to idle, and never shows it busy.
  it("is back from a save the page never showed on its way", async () => {
    const { result, save, answer } = hook("idle");

    act(() => result.current.changed());
    expect(save).toHaveBeenCalledTimes(1);
    expect(result.current.saving).toBe(true);
    await answer();
    expect(result.current).toMatchObject({ saving: false, saved: true });

    act(() => result.current.changed());
    expect(save).toHaveBeenCalledTimes(2);
  });

  it("is not back until the page shows the answer", async () => {
    const { result, save, answer, rerender } = hook("idle");
    act(() => result.current.changed());
    rerender("loading");
    act(() => result.current.changed());

    await answer();
    expect(result.current.saving).toBe(true);
    expect(save).toHaveBeenCalledTimes(1);

    rerender("idle");
    expect(save).toHaveBeenCalledTimes(2);
  });
});
