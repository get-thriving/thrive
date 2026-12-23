// A user's scores, as the WebUI gets them (ADR 0027).
import type {
  ADate,
  UserScore,
  UserScoreAtDate,
  UserScoreOverview,
} from "@jupiter/webapi-client";

/** A score of `total`, from so many tasks and big plans. */
export function aScore(total: number, inboxTasks = 0, bigPlans = 0): UserScore {
  return {
    total_score: total,
    inbox_task_cnt: inboxTasks,
    big_plan_cnt: bigPlans,
  };
}

/** The scores of the days or periods starting on `dates`, 1 point more each. */
export function scoresAt(...dates: string[]): UserScoreAtDate[] {
  return dates.map((date, idx) => ({
    date: date as ADate,
    total_score: idx + 1,
    inbox_task_cnt: idx + 1,
    big_plan_cnt: 0,
  }));
}

/**
 * An overview where every score is a plain 1, but for today's (12, from 5
 * tasks and 2 big plans), the week's (30, from 9 tasks), the best day ever
 * (20, from 3 big plans) and the lifetime (400).
 */
export function aScoreOverview(): UserScoreOverview {
  const plain = aScore(1);
  return {
    daily_score: aScore(12, 5, 2),
    weekly_score: aScore(30, 9),
    monthly_score: plain,
    quarterly_score: plain,
    yearly_score: plain,
    lifetime_score: aScore(400),
    best_quarterly_daily_score: plain,
    best_quarterly_weekly_score: plain,
    best_quarterly_monthly_score: plain,
    best_yearly_daily_score: plain,
    best_yearly_weekly_score: plain,
    best_yearly_monthly_score: plain,
    best_yearly_quarterly_score: plain,
    best_lifetime_daily_score: aScore(20, 0, 3),
    best_lifetime_weekly_score: plain,
    best_lifetime_monthly_score: plain,
    best_lifetime_quarterly_score: plain,
    best_lifetime_yearly_score: plain,
  };
}
