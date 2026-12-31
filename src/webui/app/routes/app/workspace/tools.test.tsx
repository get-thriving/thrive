import { render, screen } from "@testing-library/react";
import { createRoutesStub } from "react-router";
import { describe, expect, it } from "vitest";

import Tools, { handle } from "~/routes/app/workspace/tools";

describe("the tools", () => {
  it("show the tool opened inside them", async () => {
    const Stub = createRoutesStub([
      {
        path: "/tools",
        Component: Tools,
        children: [
          { path: "gc", Component: () => <p>The garbage collector</p> },
        ],
      },
    ]);
    render(<Stub initialEntries={["/tools/gc"]} />);

    expect(await screen.findByText("The garbage collector")).toBeTruthy();
  });

  it("are called Tools in the crumbs", () => {
    expect(handle.label).toBe("Tools");
  });
});
