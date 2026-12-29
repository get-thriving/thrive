import { describe, expect, it } from "vitest";

import {
  daysText,
  isStreakMilestone,
  streakDateText,
  streakDayKind,
  streakDays,
  streakLayerState,
  streakOverviewOn,
  streakPausedDays,
  streakRunText,
  streakStatus,
} from "#/core/gamification/streaks";
import {
  aRun,
  aStreak,
  aStreakDay,
  aStreakOverview,
} from "#/core/gamification/testing/streak";

const ENDED = aStreak(0, false);

describe("streaks", () => {
  it("counts the days of the run that goes on", () => {
    expect(streakDays(aStreak(3))).toBe(3);
    expect(streakDays(ENDED)).toBe(0);
    expect(daysText(1)).toBe("1 day");
    expect(daysText(0)).toBe("0 days");
  });

  it("lights a layer up once today is in, and does not ask on a vacation", () => {
    const vacation = aStreakOverview({ vacation_until: "2026-06-20" });

    expect(streakLayerState(aStreak(3), aStreakOverview())).toBe("lit");
    expect(streakLayerState(aStreak(3), vacation)).toBe("lit");
    expect(streakLayerState(aStreak(3, false), aStreakOverview())).toBe("open");
    expect(streakLayerState(aStreak(3, false), vacation)).toBe("off");
  });

  it("tells the days apart by the most that was done on them", () => {
    const kind = (...args: Parameters<typeof aStreakDay>) =>
      streakDayKind(aStreakDay(...args), aStreakOverview());

    expect(kind("2026-06-10", 2, 1)).toBe("habit");
    expect(kind("2026-06-10", 2)).toBe("task");
    expect(kind("2026-06-10", 1, 0, true)).toBe("task");
    expect(kind("2026-06-10", 0, 0, true)).toBe("vacation");
    expect(kind("2026-06-10")).toBe("missed");
    expect(kind("2026-06-15")).toBe("open");
    expect(
      streakDayKind(
        aStreakDay("2026-06-10", 2),
        aStreakOverview({ any_habit: null }),
      ),
    ).toBe("habit");
  });

  it("cheers what today did, or nudges for what it can still do", () => {
    const status = (...args: Parameters<typeof aStreakOverview>) =>
      streakStatus(aStreakOverview(...args));
    const open = aStreak(24, false);

    expect(status()).toBe("Brilliant! A task and a habit, both done today.");
    expect(status({ any_habit: aStreak(4, false) })).toBe(
      "Nice work, today counts! Do a habit too and make it 5 with a habit.",
    );
    expect(status({ any_habit: ENDED })).toBe(
      "Nice work, today counts! Do a habit too and start a habit streak.",
    );
    expect(status({ any_habit: null })).toBe("Nice work, today counts!");
    expect(status({ any_task: open })).toBe(
      "Keep it going! Finish any task today to make it 25.",
    );
    expect(status({ any_task: open, vacation_until: "2026-06-19" })).toBe(
      "Enjoy your time off! Your streaks are paused through 19 June.",
    );
    expect(status({ any_task: { ...ENDED, last_run: aRun(23) } })).toBe(
      "Ready for a new streak? Any task starts one, and last time you made it to 23 days!",
    );
    expect(status({ any_task: ENDED })).toBe(
      "Today's a great day to start a streak! Any task will do.",
    );
  });

  it("names the days of a run, with the year if it is another", () => {
    expect(streakDateText("2025-12-31", "2026-06-15")).toBe("31 Dec 2025");
    expect(streakRunText(aRun(3), "2026-06-15")).toBe("13 Jun to 15 Jun");
    expect(streakRunText(aRun(1), "2026-06-15")).toBe("15 Jun");
  });

  it("celebrates the first milestones and every full year", () => {
    expect([7, 30, 100, 365, 730].every(isStreakMilestone)).toBe(true);
    expect([0, 1, 8, 101, 364].some(isStreakMilestone)).toBe(false);
  });

  it("counts the days a run was paused on", () => {
    // Over the change to the summer time, which makes a day shorter.
    const run = { days: 5, start_date: "2026-03-27", end_date: "2026-04-02" };

    expect(streakPausedDays(run)).toBe(2);
    expect(streakPausedDays(aRun(9))).toBe(0);
  });

  it("starts a new day with nothing done", () => {
    const overview = aStreakOverview({ vacation_until: "2026-06-16" });

    expect(streakOverviewOn(overview, "2026-06-15")).toBe(overview);
    expect(streakOverviewOn(overview, "2026-06-16")).toMatchObject({
      today: "2026-06-16",
      any_task: { has_today: false, current_run: { days: 25 } },
      any_habit: { has_today: false },
      vacation_until: "2026-06-16",
    });
    expect(streakOverviewOn(overview, "2026-06-17").vacation_until).toBeNull();
    expect(
      streakOverviewOn(aStreakOverview({ any_habit: null }), "2026-06-16")
        .any_habit,
    ).toBeNull();
  });
});
