import { render, screen } from "@testing-library/react";
import { createMemoryRouter, RouterProvider } from "react-router";
import { describe, expect, it } from "vitest";

import { useLoaderDataSafeForAnimation } from "#/core/infra/component/use-loader-data-for-animation";

function Shows() {
  const data = useLoaderDataSafeForAnimation<() => { name: string }>();
  return <p>{data.name ?? "nothing"}</p>;
}

describe("useLoaderDataSafeForAnimation", () => {
  it("is what the route loaded", async () => {
    const router = createMemoryRouter(
      [{ path: "/", loader: () => ({ name: "Walk" }), Component: Shows }],
      { initialEntries: ["/"] },
    );

    render(<RouterProvider router={router} />);

    expect(await screen.findByText("Walk")).toBeTruthy();
  });

  it("is an empty object while a route has loaded nothing", async () => {
    const router = createMemoryRouter([{ path: "/", Component: Shows }], {
      initialEntries: ["/"],
    });

    render(<RouterProvider router={router} />);

    expect(await screen.findByText("nothing")).toBeTruthy();
  });
});
