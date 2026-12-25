import { render } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { SampleScreenView } from "~/components/sample-screen-view";

describe("a sample screen", () => {
  it("shows where it is, lights its place on the rail and draws its columns", () => {
    const { container } = render(
      <SampleScreenView
        screen={{
          id: "habits",
          label: "Habits",
          crumb: "Habits  ›  Daily",
          railIndex: 2,
          columns: [
            { kind: "list", units: 1, title: "Habits", groups: [] },
            { kind: "list", units: 2, title: "Run", groups: [] },
          ],
        }}
      />,
    );

    expect(container.querySelector(".sample-crumb")?.textContent).toBe(
      "Habits  ›  Daily",
    );
    expect(
      [...container.querySelectorAll(".sample-rail span")].map((place) =>
        place.getAttribute("data-on"),
      ),
    ).toEqual(["false", "false", "true", "false", "false", "false"]);
    expect(container.querySelectorAll(".sample-column")).toHaveLength(2);
  });
});
