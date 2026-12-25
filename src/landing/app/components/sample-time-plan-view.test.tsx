import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { SampleTimePlanView } from "~/components/sample-time-plan-view";

describe("a sample time plan", () => {
  it("shows its note, its figures, its tasks and its week", () => {
    const { container } = render(
      <SampleTimePlanView
        column={{
          kind: "timeplan",
          units: 5,
          title: "W47",
          note: "Finish the draft.",
          stats: [
            { label: "Planned", value: "9 tasks", detail: "about 14 hours" },
            { label: "Done", value: "3 of 9", percent: 33 },
          ],
          tasks: [
            { label: "Today", rows: [{ name: "Write", marker: "circle" }] },
          ],
          calendar: {
            days: [{ label: "Mon" }],
            firstHour: 8,
            hours: 2,
            events: [{ day: 0, start: 8, end: 9, name: "Run", kind: "habit" }],
          },
        }}
      />,
    );

    expect(screen.getByText("Finish the draft.")).toBeInTheDocument();
    expect(screen.getByText("about 14 hours")).toBeInTheDocument();
    expect(container.querySelectorAll(".sample-progress-track")).toHaveLength(
      1,
    );
    expect(container.querySelector(".sample-progress-track i")).toHaveStyle({
      width: "33%",
    });
    expect(screen.getByText("Today")).toBeInTheDocument();
    expect(screen.getByText("Write")).toBeInTheDocument();
    expect(container.querySelector(".sample-calendar")).toHaveAttribute(
      "data-compact",
      "true",
    );
    expect(screen.getByText("Run")).toBeInTheDocument();
  });
});
