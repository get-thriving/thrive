import { render, screen } from "@testing-library/react";
import { createRoutesStub } from "react-router";
import { describe, expect, it } from "vitest";

import Site from "~/routes/site";

describe("what every page sits in", () => {
  it("is the header, the page and the footer", async () => {
    const Stub = createRoutesStub([
      {
        path: "/",
        Component: Site,
        children: [{ index: true, Component: () => <p>The page</p> }],
      },
    ]);

    render(<Stub initialEntries={["/"]} />);

    expect(await screen.findByRole("banner")).toBeInTheDocument();
    expect(screen.getByRole("main")).toHaveTextContent("The page");
    expect(screen.getByRole("contentinfo")).toBeInTheDocument();
  });
});
