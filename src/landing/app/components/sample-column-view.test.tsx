import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { SampleColumnView } from "~/components/sample-column-view";
import type { SampleColumn } from "~/components/sample-screen";

function columnOf(column: SampleColumn) {
  return render(<SampleColumnView column={column} />).container
    .firstElementChild!;
}

describe("a sample column", () => {
  it("takes its share of the width, under its title and count", () => {
    const column = columnOf({
      kind: "list",
      units: 3,
      title: "Habits",
      count: "12",
      focused: true,
      groups: [],
    });

    expect(column).toHaveStyle({ flexGrow: "3" });
    expect(column).toHaveAttribute("data-focused", "true");
    expect(column.querySelector(".sample-column-title")).toHaveTextContent(
      "Habits",
    );
    expect(column.querySelector(".sample-column-count")).toHaveTextContent(
      "12",
    );
  });

  it("has no count when none is given", () => {
    const column = columnOf({ kind: "list", units: 1, title: "A", groups: [] });

    expect(column.querySelector(".sample-column-count")).toBeNull();
    expect(column).toHaveAttribute("data-focused", "false");
  });

  it("lists its groups and their rows", () => {
    columnOf({
      kind: "list",
      units: 1,
      title: "Habits",
      groups: [
        { label: "Daily", rows: [{ name: "Run", marker: "circle" }] },
        { label: "Weekly", rows: [{ name: "Call home", marker: "circle" }] },
      ],
    });

    expect(screen.getByText("Daily")).toBeInTheDocument();
    expect(screen.getByText("Run")).toBeInTheDocument();
    expect(screen.getByText("Call home")).toBeInTheDocument();
  });

  it("draws a calendar, a time plan or an entry by its kind", () => {
    const calendar = columnOf({
      kind: "calendar",
      units: 1,
      title: "Week",
      days: [{ label: "Mon" }],
      firstHour: 8,
      hours: 1,
      events: [],
    });
    expect(calendar.querySelector(".sample-calendar")).not.toBeNull();

    const entry = columnOf({
      kind: "entry",
      units: 1,
      title: "Entry",
      name: "W47",
      meta: "Weekly",
      answers: [],
    });
    expect(entry).toHaveTextContent("W47");
  });

  it("shows the properties of an entity and what it holds", () => {
    const column = columnOf({
      kind: "details",
      units: 2,
      title: "Project",
      name: "Homepage",
      meta: "Due Nov 30",
      properties: [
        {
          label: "Status",
          kind: "options",
          options: ["Not started", "Doing", "Done"],
          active: 1,
        },
        { label: "Owner", kind: "text", value: "Ada" },
        { label: "Progress", kind: "progress", percent: 40, value: "2 of 5" },
      ],
      sectionTitle: "Tasks",
      rows: [{ name: "Draft", marker: "circle" }],
    });

    const options = [...column.querySelectorAll(".sample-options span")];
    expect(options.map((option) => option.getAttribute("data-on"))).toEqual([
      "false",
      "true",
      "false",
    ]);
    expect(screen.getByText("Ada")).toBeInTheDocument();
    expect(column.querySelector(".sample-progress-track i")).toHaveStyle({
      width: "40%",
    });
    expect(screen.getByText("2 of 5")).toBeInTheDocument();
    expect(screen.getByText("Tasks")).toBeInTheDocument();
    expect(screen.getByText("Draft")).toBeInTheDocument();
  });
});
