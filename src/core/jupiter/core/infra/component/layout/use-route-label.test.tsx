import { render, screen } from "@testing-library/react";
import { createMemoryRouter, Outlet, RouterProvider } from "react-router";
import { describe, expect, it } from "vitest";

import { useRouteLabel } from "#/core/infra/component/layout/use-route-label";

function Label() {
  return <p>label: {useRouteLabel() ?? "none"}</p>;
}

function Both() {
  return (
    <>
      <Label />
      <Outlet />
    </>
  );
}

describe("useRouteLabel", () => {
  it("is the label of the route that renders it, not of the others", async () => {
    const router = createMemoryRouter(
      [
        {
          path: "/habits",
          handle: { label: "Habits" },
          Component: Both,
          children: [
            {
              path: ":id",
              handle: {
                label: ({ params }: { params: { id?: string } }) =>
                  `Habit ${params.id}`,
              },
              Component: Label,
            },
          ],
        },
        { path: "/plain", Component: Label },
      ],
      { initialEntries: ["/habits/3"] },
    );

    render(<RouterProvider router={router} />);

    expect(await screen.findByText("label: Habits")).toBeTruthy();
    expect(screen.getByText("label: Habit 3")).toBeTruthy();
  });

  it("is nothing for a route without a label", async () => {
    const router = createMemoryRouter([{ path: "/plain", Component: Label }], {
      initialEntries: ["/plain"],
    });

    render(<RouterProvider router={router} />);

    expect(await screen.findByText("label: none")).toBeTruthy();
  });
});
