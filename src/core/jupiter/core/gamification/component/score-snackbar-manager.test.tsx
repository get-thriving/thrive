import { act, renderHook, screen } from "@testing-library/react";
import Cookies from "js-cookie";
import { SnackbarProvider } from "notistack";
import { afterEach, describe, expect, it, vi } from "vitest";

import {
  ScoreSnackbarManager,
  useScoreActionSingleton,
} from "#/core/gamification/component/score-snackbar-manager";
import type { ScoreAction } from "#/core/gamification/scores";
import { aStreak, aStreakOverview } from "#/core/gamification/testing/streak";
import { SCORE_ACTION_COOKIE_NAME } from "#/core/infra/names";
import { OnAPhone } from "#/core/testing/on-a-phone";
import { renderWithProviders } from "#/core/testing/render";

type Score = NonNullable<ScoreAction["score"]>;
type Streak = NonNullable<ScoreAction["streak"]>;

function scored(overrides: Partial<Score> = {}): ScoreAction {
  return {
    score: {
      latest_task_score: 2,
      has_lucky_puppy_bonus: false,
      daily_total_score: 7,
      weekly_total_score: 21,
      ...overrides,
    },
    streak: null,
  };
}

/** Day 25 of any task, and day 5 of any habit, neither of them new. */
function streaked(overrides: Partial<Streak> = {}): ScoreAction {
  return {
    score: null,
    streak: {
      has_new_any_task_day: false,
      has_new_any_habit_day: false,
      streak_overview: aStreakOverview(),
      ...overrides,
    },
  };
}

function leaveInACookie(value: unknown) {
  Cookies.set(SCORE_ACTION_COOKIE_NAME, btoa(JSON.stringify(value)));
  act(() => {
    vi.advanceTimersByTime(100);
  });
}

function show(scoreAction: ScoreAction | undefined, phone = false) {
  const snackbars = (
    <SnackbarProvider>
      <ScoreSnackbarManager scoreAction={scoreAction} />
    </SnackbarProvider>
  );
  renderWithProviders(phone ? <OnAPhone>{snackbars}</OnAPhone> : snackbars);
}

afterEach(() => {
  vi.useRealTimers();
  Cookies.remove(SCORE_ACTION_COOKIE_NAME);
});

describe("useScoreActionSingleton", () => {
  it("picks up what the server left in a cookie, once", () => {
    vi.useFakeTimers();
    const { result } = renderHook(() => useScoreActionSingleton());
    expect(result.current).toEqual({});

    leaveInACookie(scored());

    expect(result.current).toEqual({
      scoreAction: scored(),
      score: scored().score,
      streakOverview: undefined,
    });
    expect(Cookies.get(SCORE_ACTION_COOKIE_NAME)).toBeUndefined();
  });

  it("remembers the scores and the streaks of the actions before", () => {
    vi.useFakeTimers();
    const { result } = renderHook(() => useScoreActionSingleton());

    leaveInACookie(streaked());
    leaveInACookie(scored());

    expect(result.current).toEqual({
      scoreAction: scored(),
      score: scored().score,
      streakOverview: aStreakOverview(),
    });

    leaveInACookie(streaked());

    expect(result.current.scoreAction).toEqual(streaked());
    expect(result.current.score).toEqual(scored().score);
  });

  it("drops a cookie it does not know", () => {
    vi.useFakeTimers();
    const { result } = renderHook(() => useScoreActionSingleton());

    leaveInACookie({ latest_task_score: 2 });

    expect(result.current).toEqual({});
    expect(Cookies.get(SCORE_ACTION_COOKIE_NAME)).toBeUndefined();
  });
});

describe("ScoreSnackbarManager", () => {
  it("cheers a score, with the day's and the week's totals", async () => {
    show(scored());

    expect(
      await screen.findByText(
        "⭐ Great! You scored 2 points! Which brings your total for today to 7 and for this week to 21.",
      ),
    ).toBeTruthy();
  });

  it("commiserates a lost point, and a lucky puppy, without the totals on a phone", async () => {
    show(scored({ latest_task_score: -1, has_lucky_puppy_bonus: true }), true);

    expect(
      await screen.findByText(
        /^😿 Snap! You lost 1 point! You got a 🐶lucky puppy🐶 bonus!$/u,
      ),
    ).toBeTruthy();
  });

  it("opens with the new day of the streaks", async () => {
    const both = { has_new_any_task_day: true, has_new_any_habit_day: true };
    show({ ...streaked(both), score: scored().score }, true);

    expect(
      await screen.findByText(
        "🔥 Day 25, and day 5 with a habit! You scored 2 points!",
      ),
    ).toBeTruthy();
  });

  it.each([
    [
      { has_new_any_task_day: true, has_new_any_habit_day: false },
      "🔥 Day 25 of your streak!",
    ],
    [
      { has_new_any_task_day: false, has_new_any_habit_day: true },
      "🔥 Day 5 with a habit!",
    ],
  ])("says which streak has a new day, with no score", async (days, text) => {
    show(streaked(days));

    expect(await screen.findByText(text)).toBeTruthy();
  });

  it("says nothing with nothing scored, no new day, or a milestone", () => {
    show(undefined);
    show(streaked());
    show(
      streaked({
        has_new_any_task_day: true,
        streak_overview: aStreakOverview({ any_task: aStreak(30) }),
      }),
    );

    expect(screen.queryByRole("alert")).toBeNull();
  });
});
