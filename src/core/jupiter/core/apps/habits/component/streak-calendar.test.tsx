import type { ADate, HabitStreakMark, Timestamp } from "@jupiter/webapi-client";
import { InboxTaskStatus } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import type { ComponentProps } from "react";
import { describe, expect, it } from "vitest";

import { HabitStreakCalendar } from "#/core/apps/habits/component/streak-calendar";
import { aHabit } from "#/core/apps/habits/testing/habit";
import { renderWithProviders } from "#/core/testing/render";

type Props = ComponentProps<typeof HabitStreakCalendar>;

function mark(date: string, ...statuses: InboxTaskStatus[]): HabitStreakMark {
  return {
    created_time: "2026-06-01T09:00:00Z" as Timestamp,
    last_modified_time: "2026-06-01T09:00:00Z" as Timestamp,
    habit_ref_id: "3",
    date: date as ADate,
    statuses: Object.fromEntries(statuses.map((status, i) => [`${i}`, status])),
  };
}

function show(overrides: Partial<Props> = {}) {
  return renderWithProviders(
    <HabitStreakCalendar
      earliestDate={"2026-06-01" as ADate}
      latestDate={"2026-06-17" as ADate}
      currentToday={"2026-06-17" as ADate}
      habit={aHabit("3", "Stretch")}
      streakMarks={[]}
      inactivePeriods={[]}
      {...overrides}
    />,
  );
}

/** The columns of the calendar, one a week: a cell for the week, then a day each. */
function weeks(container: HTMLElement): HTMLElement[] {
  return Array.from(
    container.querySelectorAll<HTMLElement>(".MuiStack-root > .MuiBox-root"),
  ).filter((column) => column.childElementCount === 9);
}

describe("HabitStreakCalendar", () => {
  it("shows a column a week, from the earliest date's to the latest's", async () => {
    const { container } = show();

    expect(await screen.findByText(/From 2026-06-01/u)).toBeTruthy();
    expect(screen.getByText(/To 2026-06-17/u)).toBeTruthy();
    expect(weeks(container)).toHaveLength(3);
  });

  it("keeps the latest week when the latest date starts it", async () => {
    // 2026-06-15 is a Monday.
    const { container } = show({
      latestDate: "2026-06-15" as ADate,
      currentToday: "2026-06-15" as ADate,
    });

    await screen.findByText(/From 2026-06-01/u);
    expect(weeks(container)).toHaveLength(3);
  });

  it("colours a day by how much of it was done", async () => {
    const { container } = show({
      streakMarks: [
        mark("2026-06-02", InboxTaskStatus.DONE),
        mark("2026-06-03", InboxTaskStatus.NOT_DONE),
      ],
    });

    await screen.findByText(/From 2026-06-01/u);
    const [first] = weeks(container);
    // The week cell and a spacer come first, then Monday, Tuesday, Wednesday.
    const tuesday = first.children[3].firstElementChild as HTMLElement;
    const wednesday = first.children[4].firstElementChild as HTMLElement;
    expect(getComputedStyle(tuesday).backgroundColor).toBe("#81c784");
    expect(getComputedStyle(wednesday).backgroundColor).toBe("#e57373");
  });

  it("names its range, or nothing, and goes four weeks either way", async () => {
    show({
      label: "June",
      showNav: true,
      getNavUrl: (from, to) => `/streak?from=${from}&to=${to}`,
    });

    expect(await screen.findByText("June")).toBeTruthy();
    expect(
      screen
        .getByRole("link", { name: "previous-interval" })
        .getAttribute("href"),
    ).toBe("/streak?from=2026-05-04&to=2026-05-20");
    expect(
      screen.getByRole("link", { name: "next-interval" }).getAttribute("href"),
    ).toBe("/streak?from=2026-06-29&to=2026-07-15");
  });

  it("can leave its label out", async () => {
    const { container } = show({ noLabel: true });

    await Promise.resolve();
    expect(container.textContent).not.toContain("From");
  });
});
