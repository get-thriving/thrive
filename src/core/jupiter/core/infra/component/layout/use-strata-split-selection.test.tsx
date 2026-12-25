import { act, render } from "@testing-library/react";
import { useState } from "react";
import { createMemoryRouter, RouterProvider } from "react-router";
import { describe, expect, it } from "vitest";

import { useStrataSplitSelection } from "#/core/infra/component/layout/use-strata-split-selection";

function Split() {
  const [host, setHost] = useState<HTMLElement | null>(null);
  useStrataSplitSelection(host);
  return (
    <section data-strata-column="">
      <div ref={setHost}>
        <div data-strata-item="" tabIndex={-1} id="a">
          <a href="/habits/1">A</a>
        </div>
        <div data-strata-item="" tabIndex={-1} id="b">
          <a href="/habits/2">B</a>
        </div>
      </div>
    </section>
  );
}

function remembered(): string[] {
  return Array.from(document.querySelectorAll("[data-strata-remembered]")).map(
    (it) => it.id,
  );
}

async function at(path: string) {
  const router = createMemoryRouter([{ path: "*", Component: Split }], {
    initialEntries: [path],
  });
  render(<RouterProvider router={router} />);
  await act(async () => {});
}

describe("useStrataSplitSelection", () => {
  it("marks the item open beside the list", async () => {
    await at("/habits/2");

    expect(remembered()).toEqual(["b"]);
  });

  it("marks the item the person last went to", async () => {
    await at("/elsewhere");
    expect(remembered()).toEqual([]);

    act(() => document.getElementById("a")!.focus());

    expect(remembered()).toEqual(["a"]);
  });
});
