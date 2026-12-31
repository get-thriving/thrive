import { act, render, screen } from "@testing-library/react";
import { createMemoryRouter, RouterProvider } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";

import {
  StrataColumnsContext,
  type StrataColumnsApi,
} from "#/core/infra/component/layout/strata-columns-context";
import { useStrataPosition } from "#/core/infra/component/layout/use-strata-position";
import { DEFAULT_KEY_BINDINGS } from "#/core/infra/strata/strata-key-defaults";

vi.mock("#/core/infra/component/use-strata-key-bindings", () => ({
  useStrataKeyBindings: () => DEFAULT_KEY_BINDINGS,
}));

function Leaf({ active }: { active: boolean }) {
  const position = useStrataPosition("leaf", active);
  return (
    <>
      <section data-strata-column="" data-strata-column-key="list">
        {["1", "2", "3"].map((id) => (
          <div key={id} data-strata-item="">
            <a href={`/habits/${id}`}>Habit {id}</a>
          </div>
        ))}
      </section>
      <p>
        {position === null
          ? "nowhere"
          : `${position.number} of ${position.total} ${position.hasPrevious} ${position.hasNext}`}
      </p>
      <button onClick={() => position?.go(1)}>next</button>
    </>
  );
}

function start(at: string, phone = false, active = false) {
  const columns = {
    phone,
    slots: [
      { key: "list", kind: "route" },
      { key: "leaf", kind: "route" },
    ],
  } as unknown as StrataColumnsApi;
  const router = createMemoryRouter(
    [
      {
        path: "/habits/:id",
        Component: () => (
          <StrataColumnsContext.Provider value={columns}>
            <Leaf active={active} />
          </StrataColumnsContext.Provider>
        ),
      },
    ],
    { initialEntries: [at] },
  );
  render(<RouterProvider router={router} />);
  for (const item of document.querySelectorAll<HTMLElement>(
    "[data-strata-item]",
  )) {
    item.scrollIntoView = () => {};
  }
  return router;
}

describe("useStrataPosition", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("says where the open item is in the list before it", async () => {
    start("/habits/2?q=1");

    expect(await screen.findByText("2 of 3 true true")).toBeTruthy();
  });

  it("goes to the next item in place, keeping the query", async () => {
    const router = start("/habits/2?q=1");
    await screen.findByText("2 of 3 true true");

    await act(async () => {
      screen.getByRole("button", { name: "next" }).click();
    });

    expect(router.state.location.pathname).toBe("/habits/3");
    expect(router.state.location.search).toBe("?q=1");
    expect(router.state.historyAction).toBe("REPLACE");
    expect(screen.getByText("3 of 3 true false")).toBeTruthy();
  });

  it("moves along by its keys while active", async () => {
    const router = start("/habits/2", false, true);
    await screen.findByText("2 of 3 true true");

    await act(async () => {
      window.dispatchEvent(new KeyboardEvent("keydown", { key: "o" }));
    });

    expect(router.state.location.pathname).toBe("/habits/1");
  });

  it("is nowhere on a phone, or for an item the list does not have", async () => {
    start("/habits/2", true);
    expect(await screen.findByText("nowhere")).toBeTruthy();
  });

  it("is nowhere for an item reached from elsewhere", async () => {
    start("/habits/9");
    expect(await screen.findByText("nowhere")).toBeTruthy();
  });
});
