import { render } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { SampleCalendarView } from "~/components/sample-calendar-view";

const CALENDAR = {
  days: [{ label: "Mon" }, { label: "Tue", today: true }],
  firstHour: 8,
  hours: 4,
  events: [
    { day: 1, start: 9, end: 11, name: "Run", kind: "habit" as const },
    { day: 0, start: 8, end: 9, name: "Dishes", kind: "chore" as const },
  ],
};

describe("a sample calendar", () => {
  it("has a column a day, with today marked", () => {
    const { container } = render(<SampleCalendarView calendar={CALENDAR} />);
    const days = container.querySelectorAll(".sample-calendar-day");

    expect(days).toHaveLength(2);
    expect(days[1]).toHaveAttribute("data-today", "true");
    expect(days[0]).toHaveAttribute("data-today", "false");
  });

  it("marks each hour it shows", () => {
    const { container } = render(<SampleCalendarView calendar={CALENDAR} />);

    expect(
      [...container.querySelectorAll(".sample-calendar-hours span")].map(
        (hour) => hour.textContent,
      ),
    ).toEqual(["8", "9", "10", "11"]);
  });

  it("places each event on its day, by when it starts and how long it is", () => {
    const { container } = render(<SampleCalendarView calendar={CALENDAR} />);
    const [monday, tuesday] = container.querySelectorAll(
      ".sample-calendar-day",
    );

    expect(monday).toHaveTextContent("Dishes");
    const run = tuesday.querySelector(".sample-calendar-event")!;
    expect(run).toHaveTextContent("Run");
    expect(run).toHaveAttribute("data-kind", "habit");
    expect(run).toHaveStyle({ top: "25%", height: "50%" });
  });

  it("is compact when asked", () => {
    const { container } = render(
      <SampleCalendarView calendar={CALENDAR} compact />,
    );

    expect(container.firstElementChild).toHaveAttribute("data-compact", "true");
  });
});
