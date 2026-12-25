import { act, renderHook, screen } from "@testing-library/react";
import Cookies from "js-cookie";
import { SnackbarProvider } from "notistack";
import { afterEach, describe, expect, it, vi } from "vitest";

import {
  ScoreSnackbarManager,
  useScoreActionSingleton,
} from "#/core/gamification/component/score-snackbar-manager";
import type { ScoreAction } from "#/core/gamification/scores";
import { SCORE_ACTION_COOKIE_NAME } from "#/core/infra/names";
import { OnAPhone } from "#/core/testing/on-a-phone";
import { renderWithProviders } from "#/core/testing/render";

function scored(overrides: Partial<ScoreAction> = {}): ScoreAction {
  return {
    latest_task_score: 2,
    has_lucky_puppy_bonus: false,
    daily_total_score: 7,
    weekly_total_score: 21,
    ...overrides,
  };
}

afterEach(() => {
  vi.useRealTimers();
  Cookies.remove(SCORE_ACTION_COOKIE_NAME);
});

describe("useScoreActionSingleton", () => {
  it("picks up the score the server left in a cookie, once", () => {
    vi.useFakeTimers();
    const { result } = renderHook(() => useScoreActionSingleton());
    expect(result.current).toBeUndefined();

    Cookies.set(SCORE_ACTION_COOKIE_NAME, btoa(JSON.stringify(scored())));
    act(() => {
      vi.advanceTimersByTime(100);
    });

    expect(result.current).toEqual(scored());
    expect(Cookies.get(SCORE_ACTION_COOKIE_NAME)).toBeUndefined();
  });
});

describe("ScoreSnackbarManager", () => {
  it("cheers a score, with the day's and the week's totals", async () => {
    renderWithProviders(
      <SnackbarProvider>
        <ScoreSnackbarManager scoreAction={scored()} />
      </SnackbarProvider>,
    );

    expect(
      await screen.findByText(
        "⭐ Great! You scored 2 points! Which brings your total for today to 7 and for this week to 21.",
      ),
    ).toBeTruthy();
  });

  it("commiserates a lost point, and a lucky puppy, without the totals on a phone", async () => {
    renderWithProviders(
      <OnAPhone>
        <SnackbarProvider>
          <ScoreSnackbarManager
            scoreAction={scored({
              latest_task_score: -1,
              has_lucky_puppy_bonus: true,
            })}
          />
        </SnackbarProvider>
      </OnAPhone>,
    );

    expect(
      await screen.findByText(
        /^😿 Snap! You lost 1 point! You got a 🐶lucky puppy🐶 bonus!$/u,
      ),
    ).toBeTruthy();
  });

  it("says nothing with nothing scored", () => {
    renderWithProviders(
      <SnackbarProvider>
        <ScoreSnackbarManager scoreAction={undefined} />
      </SnackbarProvider>,
    );

    expect(screen.queryByRole("alert")).toBeNull();
  });
});
