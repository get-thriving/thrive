import { render, screen } from "@testing-library/react";
import { createMemoryRouter, Outlet, RouterProvider } from "react-router";
import { describe, expect, it } from "vitest";

import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { useStrataPath } from "#/core/infra/strata/use-strata-path";

function Path() {
  const path = useStrataPath();
  return <p>{path.map((spec) => `${spec.kind}:${spec.size}`).join(",")}</p>;
}

describe("useStrataPath", () => {
  it("is the panels the url opens", async () => {
    const router = createMemoryRouter(
      [
        {
          path: "/app/workspace/apps/habits",
          handle: { displayType: DisplayType.TRUNK },
          Component: Outlet,
          children: [
            {
              path: ":id",
              handle: { displayType: DisplayType.LEAF },
              Component: Path,
            },
          ],
        },
      ],
      { initialEntries: ["/app/workspace/apps/habits/3"] },
    );

    render(<RouterProvider router={router} />);

    expect(await screen.findByText("route:3,route:2")).toBeTruthy();
  });
});
