import { render, screen } from "@testing-library/react";
import { createRoutesStub } from "react-router";
import { describe, expect, it } from "vitest";

import DocsLayout from "#/core/apps/docs/routes/docs";

describe("the docs app", () => {
  it("shows the page inside it", async () => {
    const Stub = createRoutesStub([
      {
        path: "/docs",
        Component: DocsLayout,
        children: [{ path: "7", Component: () => <p>The folder</p> }],
      },
    ]);

    render(<Stub initialEntries={["/docs/7"]} />);

    expect(await screen.findByText("The folder")).toBeTruthy();
  });
});
