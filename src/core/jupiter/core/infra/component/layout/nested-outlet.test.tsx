import { act, render, screen } from "@testing-library/react";
import { useState } from "react";
import { createMemoryRouter, RouterProvider } from "react-router";
import { describe, expect, it } from "vitest";

import { NestedOutlet } from "#/core/infra/component/layout/nested-outlet";
import {
  StrataSectionsContext,
  type StrataSectionsContextValue,
  useStrataSections,
} from "#/core/infra/component/strata-sections-context";

function Form() {
  const [typed] = useState(() => Math.random().toString());
  const sections = useStrataSections();
  return (
    <p>
      form {typed} {sections === null ? "alone" : "stacked"}
    </p>
  );
}

describe("NestedOutlet", () => {
  it("draws the nested panel apart from the stack, anew for each Create & Another", async () => {
    const router = createMemoryRouter(
      [
        {
          path: "/habits",
          Component: () => (
            <StrataSectionsContext.Provider
              value={{ panelId: "x" } as StrataSectionsContextValue}
            >
              <NestedOutlet />
            </StrataSectionsContext.Provider>
          ),
          children: [{ path: "new", Component: Form }],
        },
      ],
      { initialEntries: ["/habits/new"] },
    );
    render(<RouterProvider router={router} />);

    const first = (await screen.findByText(/^form /u)).textContent;
    expect(first).toMatch(/alone$/u);

    await act(async () => {
      await router.navigate("/habits/new?createAnotherNonce=1");
    });

    expect(screen.getByText(/^form /u).textContent).not.toBe(first);
  });
});
