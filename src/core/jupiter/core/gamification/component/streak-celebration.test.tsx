import type { UserStreakOverview } from "@jupiter/webapi-client";
import { fireEvent, screen, waitFor } from "@testing-library/react";
import { useState } from "react";
import { describe, expect, it } from "vitest";

import { StreakCelebration } from "#/core/gamification/component/streak-celebration";
import type { ScoreAction } from "#/core/gamification/scores";
import {
  aStreak,
  aStreakHistory,
  aStreakOverview,
} from "#/core/gamification/testing/streak";
import { OnAPhone } from "#/core/testing/on-a-phone";
import { renderWithProviders } from "#/core/testing/render";

function reached(
  days: number,
  overrides: Partial<UserStreakOverview> = {},
): ScoreAction {
  return {
    score: null,
    streak: {
      has_new_any_task_day: true,
      has_new_any_habit_day: false,
      streak_overview: aStreakOverview({
        any_task: aStreak(days),
        ...overrides,
      }),
    },
  };
}

function show(scoreAction: ScoreAction | undefined) {
  return renderWithProviders(<StreakCelebration scoreAction={scoreAction} />, {
    routes: [
      {
        path: "/app/workspace/gamification",
        loader: () => ({ userStreakHistory: aStreakHistory() }),
        Component: () => <p>The streaks</p>,
      },
    ],
  });
}

describe("StreakCelebration", () => {
  it("celebrates a milestone, with the days that made it", async () => {
    const { user } = show(reached(7));

    expect(
      screen.getByRole("dialog", { name: "7 days in a row" }),
    ).toBeTruthy();
    expect(screen.getByText("5 in a row with a habit.")).toBeTruthy();
    expect(screen.queryByText(/^Paused/u)).toBeNull();
    const days = await screen.findByRole("img", {
      name: "The days of the streak since 9 June",
    });
    expect(days.querySelectorAll("[data-kind]")).toHaveLength(7);

    await user.click(screen.getByRole("button", { name: "I'm on it!" }));
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
  });

  it("shows only the last weeks of a long one, and says it was paused", async () => {
    const run = { days: 100, start_date: "2026-03-04", end_date: "2026-06-15" };
    show(
      reached(100, {
        any_task: aStreak(100, true, { current_run: run }),
        any_habit: aStreak(0, false),
      }),
    );

    expect(screen.getByText("Paused for 4 days of vacation.")).toBeTruthy();
    expect(screen.queryByText(/with a habit/u)).toBeNull();
    const days = await screen.findByRole("img", {
      name: "The days of the streak since 11 May",
    });
    expect(days.querySelectorAll("[data-kind]")).toHaveLength(5 * 7 + 1);
  });

  it("leads to the streaks, on a phone and with no habits too", async () => {
    const { user } = renderWithProviders(
      <OnAPhone>
        <StreakCelebration scoreAction={reached(30, { any_habit: null })} />
      </OnAPhone>,
      {
        routes: [
          {
            path: "/app/workspace/gamification",
            loader: () => ({ userStreakHistory: null }),
            Component: () => <p>The streaks</p>,
          },
        ],
      },
    );

    await user.click(screen.getByRole("link", { name: "See streaks" }));

    expect(await screen.findByText("The streaks")).toBeTruthy();
  });

  it("celebrates every other new day too, with its points", async () => {
    const { user } = show({
      ...reached(8),
      score: {
        latest_task_score: 2,
        has_lucky_puppy_bonus: false,
        daily_total_score: 2,
        weekly_total_score: 9,
      },
    });

    expect(
      screen.getByRole("dialog", { name: "8 days in a row" }),
    ).toBeTruthy();
    expect(screen.getByText("You scored 2 points!")).toBeTruthy();
    expect(screen.queryByRole("link", { name: "See streaks" })).toBeNull();
    expect(screen.queryByRole("img")).toBeNull();

    await user.click(screen.getByRole("button", { name: "I'm on it!" }));
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
  });

  it("welcomes the first day of a new streak", () => {
    show(reached(1));

    expect(
      screen.getByRole("dialog", { name: "1 day into a new streak" }),
    ).toBeTruthy();
  });

  it("stays up when something else gets done before it is dismissed", async () => {
    const second = reached(8);
    second.streak!.has_new_any_task_day = false;
    function TwoInARow() {
      const [action, setAction] = useState(reached(8));
      return (
        <>
          <button onClick={() => setAction(second)}>Another</button>
          <StreakCelebration scoreAction={action} />
        </>
      );
    }
    renderWithProviders(<TwoInARow />);

    fireEvent.click(screen.getByText("Another"));

    expect(
      screen.getByRole("dialog", { name: "8 days in a row" }),
    ).toBeTruthy();
  });

  it("stays out of the way when the streak did not get longer", () => {
    const sameDay = reached(8);
    sameDay.streak!.has_new_any_task_day = false;
    show(sameDay);
    show(undefined);

    expect(screen.queryByRole("dialog")).toBeNull();
  });
});
