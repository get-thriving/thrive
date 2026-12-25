import { act, render, screen, waitFor } from "@testing-library/react";
import { createMemoryRouter, Outlet, RouterProvider } from "react-router";
import { describe, expect, it } from "vitest";

import { NavigationProgress } from "#/core/infra/component/navigation-progress";

describe("NavigationProgress", () => {
  it("shows a bar while a slow page loads, and not for a quick one", async () => {
    let finish = () => {};
    const router = createMemoryRouter(
      [
        {
          path: "/",
          Component: () => (
            <>
              <NavigationProgress />
              <Outlet />
            </>
          ),
          children: [
            { index: true, Component: () => <p>home</p> },
            { path: "quick", Component: () => <p>quick</p> },
            {
              path: "slow",
              loader: () =>
                new Promise<null>((resolve) => {
                  finish = () => resolve(null);
                }),
              Component: () => <p>slow</p>,
            },
          ],
        },
      ],
      { initialEntries: ["/"] },
    );
    render(<RouterProvider router={router} />);
    await screen.findByText("home");

    await act(async () => {
      await router.navigate("/quick");
    });
    expect(screen.queryByLabelText("Loading")).toBeNull();

    act(() => {
      void router.navigate("/slow");
    });
    expect(screen.queryByLabelText("Loading")).toBeNull();
    expect(await screen.findByLabelText("Loading")).toBeTruthy();

    act(() => finish());
    await screen.findByText("slow");
    await waitFor(() => expect(screen.queryByLabelText("Loading")).toBeNull());
  });
});
