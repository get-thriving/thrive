import { act, screen } from "@testing-library/react";
import { useEffect, useState } from "react";
import { describe, expect, it, vi } from "vitest";

import type { InlineRow } from "#/core/infra/component/use-inline-row";
import {
  UNDO_FOR_MS,
  useInlineRow,
} from "#/core/infra/component/use-inline-row";
import { renderWithProviders } from "#/core/testing/render";
import { recordPosts } from "#/core/testing/route-page";

const PATH = "/things/1";

const SAVED = { theType: "no-error-some-data", data: {} };
const REFUSED = {
  theType: "some-error-no-data",
  globalError: "No, not that",
  fieldErrors: {},
};

let current: InlineRow<string>;

function Row(props: { saved: string }) {
  const row = useInlineRow({
    action: PATH,
    row: "word",
    saved: props.saved,
    toFields: (word: string) => ({ word }),
    validate: (word) => (word === "" ? "Say something" : null),
  });
  // The test drives the row from outside, as its controls would.
  useEffect(() => {
    current = row;
  });
  return (
    <span data-testid="row" data-state={row.state}>
      {row.value}|{row.message ?? ""}|{String(row.canUndo)}|{row.savedCount}
    </span>
  );
}

let setServerValue: (value: string) => void;

// The server's value, as a page's loader gives it, changing under the row.
function Server() {
  const [saved, setSaved] = useState("one");
  useEffect(() => {
    setServerValue = setSaved;
  }, []);
  return <Row saved={saved} />;
}

function show(saved = "one", answer: unknown = SAVED) {
  const posts = recordPosts(answer);
  const rendered = renderWithProviders(<Row saved={saved} />, {
    path: PATH,
    action: posts.action,
  });
  return { ...rendered, posts };
}

function shown(): {
  value: string;
  message: string;
  canUndo: string;
  savedCount: string;
  state: string;
} {
  const element = screen.getByTestId("row");
  const [value, message, canUndo, savedCount] = element.textContent!.split("|");
  return { value, message, canUndo, savedCount, state: element.dataset.state! };
}

async function settled() {
  await expect.poll(() => shown().state).not.toBe("saving");
}

describe("useInlineRow", () => {
  it("posts the row with intent=row when a value is committed", async () => {
    const { posts } = show();
    await screen.findByTestId("row");

    act(() => current.commit("two"));

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "word", word: "two" });
    await expect.poll(() => shown().state).toBe("saved");
    expect(shown()).toMatchObject({
      value: "two",
      canUndo: "true",
      savedCount: "1",
    });
  });

  it("offers Undo for a few seconds after a save, then not", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    try {
      show();
      await screen.findByTestId("row");

      act(() => current.commit("two"));
      await expect.poll(() => shown().savedCount).toBe("1");
      expect(shown().canUndo).toBe("true");

      act(() => {
        vi.advanceTimersByTime(UNDO_FOR_MS);
      });
      expect(shown()).toMatchObject({ value: "two", canUndo: "false" });
    } finally {
      vi.useRealTimers();
    }
  });

  it("posts nothing for an edit until it is committed, nor for no change", async () => {
    const { posts } = show();
    await screen.findByTestId("row");

    act(() => current.edit("tw"));
    expect(shown().value).toBe("tw");
    act(() => current.edit("one"));
    act(() => current.commit());

    expect(posts.all).toHaveLength(0);
    expect(shown().state).toBe("idle");
  });

  it("holds a value that would be refused, and puts back the saved one", async () => {
    const { posts } = show();
    await screen.findByTestId("row");

    act(() => current.commit(""));

    expect(shown()).toMatchObject({ state: "held", message: "Say something" });
    expect(posts.all).toHaveLength(0);

    act(() => current.revert());

    expect(shown()).toMatchObject({ state: "idle", value: "one", message: "" });
  });

  it("says what was refused, keeps the value on show, and sends it again on retry", async () => {
    const { posts } = show("one", REFUSED);
    await screen.findByTestId("row");

    act(() => current.commit("two"));

    await expect.poll(() => shown().state).toBe("failed");
    expect(shown()).toMatchObject({
      value: "two",
      message: "No, not that",
      canUndo: "false",
    });

    act(() => current.retry());
    await expect.poll(() => posts.all.length).toBe(2);
    await settled();

    // The same value is sent again too once it was refused.
    act(() => current.commit("two"));
    await expect.poll(() => posts.all.length).toBe(3);
    await settled();

    act(() => current.revert());
    expect(shown()).toMatchObject({ state: "idle", value: "one" });
  });

  it("says why when a refusal names a field only, or nothing", async () => {
    const { posts } = show("one", {
      theType: "some-error-no-data",
      globalError: null,
      fieldErrors: {},
    });
    await screen.findByTestId("row");

    act(() => current.commit("two"));

    await expect.poll(() => shown().message).toBe("Not saved");
    expect(posts.all).toHaveLength(1);
  });

  it("puts back the value from before the last change saved", async () => {
    const { posts } = show();
    await screen.findByTestId("row");

    act(() => current.commit("two"));
    await expect.poll(() => shown().state).toBe("saved");

    act(() => current.undo());

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "word", word: "one" });
    await settled();
    // An undo is not itself undone.
    expect(shown().canUndo).toBe("false");
    act(() => current.undo());
    expect(posts.all).toHaveLength(2);
  });

  it("waits for typing to stop when told to, and sends the last value", async () => {
    const { posts } = show();
    await screen.findByTestId("row");

    act(() => current.commit("t", 50));
    act(() => current.commit("tw", 50));
    act(() => current.commit("two", 50));

    expect(shown().value).toBe("two");
    expect(posts.all).toHaveLength(0);
    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "word", word: "two" });
    expect(posts.all).toHaveLength(1);
  });

  it("drops a wait for typing when the value is edited again", async () => {
    const { posts } = show();
    await screen.findByTestId("row");

    act(() => current.commit("two", 20));
    act(() => current.edit("three"));
    await new Promise((resolve) => setTimeout(resolve, 60));

    expect(posts.all).toHaveLength(0);
  });

  it("shows a new value from the server, once nothing is pending", async () => {
    const posts = recordPosts(SAVED);
    renderWithProviders(<Server />, { path: PATH, action: posts.action });
    await screen.findByTestId("row");

    act(() => setServerValue("four"));
    await expect.poll(() => shown().value).toBe("four");

    // A change held stays on show over what the server has.
    act(() => current.commit(""));
    act(() => setServerValue("five"));
    expect(shown().value).toBe("");
  });
});
