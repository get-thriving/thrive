// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  Difficulty,
  Eisen,
  JournalGenerationApproach,
  RecurringTaskPeriod,
} from "@jupiter/webapi-client";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { expectPost } from "#/core/testing/route-cases";
import { action, loader } from "#/core/apps/journals/routes/journals/settings";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/journals/settings";

describe("the journal settings", () => {
  it("loads the settings", async () => {
    apiClient.journals.journalLoadSettings.mockResolvedValue({
      periods: [RecurringTaskPeriod.DAILY],
      generation_approach: JournalGenerationApproach.BOTH_JOURNAL_AND_TASK,
      generation_in_advance_days: { daily: 1 },
      writing_task_gen_params: null,
      writing_task_scheduling_params: null,
      include_aspects_in_note: true,
      include_goals_in_note: false,
      writing_tasks: [],
    } as never);

    expect(await loader(loaderArgs(PATH))).toMatchObject({
      periods: [RecurringTaskPeriod.DAILY],
      generationInAdvanceDays: { daily: 1 },
      includeAspectsInNote: true,
      writingTasks: [],
    });
  });

  it("saves the periods and how far ahead each one is made", async () => {
    await expectPost(action, {
      path: PATH,
      form: {
        intent: "update",
        periods: `${RecurringTaskPeriod.DAILY},${RecurringTaskPeriod.WEEKLY}`,
        generationApproach: JournalGenerationApproach.BOTH_JOURNAL_AND_TASK,
        generationInAdvanceDaysForDaily: "1",
        generationInAdvanceDaysForWeekly: "3",
        generationInAdvanceDaysForMonthly: "7",
        generationInAdvanceDaysForQuarterly: "14",
        generationInAdvanceDaysForYearly: "30",
        writingTaskEisen: Eisen.REGULAR,
        writingTaskDifficulty: Difficulty.EASY,
        includeGoalsInNote: "on",
      },
      calls: "journals.journalUpdateSettings",
      with: expect.objectContaining({
        periods: {
          should_change: true,
          value: [RecurringTaskPeriod.DAILY, RecurringTaskPeriod.WEEKLY],
        },
        generation_in_advance_days: {
          should_change: true,
          value: {
            [RecurringTaskPeriod.DAILY]: 1,
            [RecurringTaskPeriod.WEEKLY]: 3,
            [RecurringTaskPeriod.MONTHLY]: 7,
            [RecurringTaskPeriod.QUARTERLY]: 14,
            [RecurringTaskPeriod.YEARLY]: 30,
          },
        },
        writing_task_eisen: { should_change: true, value: Eisen.REGULAR },
        include_aspects_in_note: { should_change: true, value: false },
        include_goals_in_note: { should_change: true, value: true },
      }),
      to: PATH,
    });
  });

  it("leaves out the periods it is not told about", async () => {
    await expectPost(action, {
      path: PATH,
      form: {
        intent: "update",
        periods: RecurringTaskPeriod.DAILY,
        generationApproach: JournalGenerationApproach.ONLY_JOURNAL,
        generationInAdvanceDaysForDaily: "2",
      },
      calls: "journals.journalUpdateSettings",
      with: expect.objectContaining({
        generation_in_advance_days: {
          should_change: true,
          value: { [RecurringTaskPeriod.DAILY]: 2 },
        },
      }),
      to: PATH,
    });
  });

  it("makes the journals again", async () => {
    await expectPost(action, {
      path: PATH,
      form: { intent: "regen" },
      calls: "journals.journalRegen",
      with: {},
      to: PATH,
    });
  });
});
