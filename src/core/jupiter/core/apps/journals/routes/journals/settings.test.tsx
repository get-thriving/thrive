import { screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import {
  Difficulty,
  Eisen,
  JournalGenerationApproach,
  RecurringTaskPeriod,
  WorkspaceFeature,
} from "@jupiter/webapi-client";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { expectPost } from "#/core/testing/route-cases";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";
import { aWorkspace } from "#/core/workspaces/testing/workspace";
import * as page from "#/core/apps/journals/routes/journals/settings";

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

    expect(await page.loader(loaderArgs(PATH))).toMatchObject({
      periods: [RecurringTaskPeriod.DAILY],
      generationInAdvanceDays: { daily: 1 },
      includeAspectsInNote: true,
      writingTasks: [],
    });
  });

  it("saves the periods and how far ahead each one is made", async () => {
    await expectPost(page.action, {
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
    await expectPost(page.action, {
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
    await expectPost(page.action, {
      path: PATH,
      form: { intent: "regen" },
      calls: "journals.journalRegen",
      with: {},
      to: PATH,
    });
  });
});

function field(name: string): HTMLInputElement {
  return document.querySelector(`input[name="${name}"]`) as HTMLInputElement;
}

async function approach(id: string): Promise<HTMLElement> {
  await screen.findByRole("button", { name: "Save" });
  return document.getElementById(id) as HTMLElement;
}

// Journals of a week and a month, the week's made three days ahead.
const LOADED = {
  periods: [RecurringTaskPeriod.WEEKLY, RecurringTaskPeriod.MONTHLY],
  generationApproach: JournalGenerationApproach.ONLY_JOURNAL,
  generationInAdvanceDays: { [RecurringTaskPeriod.WEEKLY]: 3 },
  writingTaskGenParams: null,
  writingTaskSchedulingParams: null,
  includeAspectsInNote: true,
  includeGoalsInNote: false,
  writingTasks: [anInboxTask("1", { name: "Write about the week" } as never)],
};

function show(
  options: {
    loaded?: object;
    without?: WorkspaceFeature[];
    phone?: boolean;
  } = {},
) {
  return renderRoute(page, {
    path: PATH,
    phone: options.phone,
    loaderData: { ...LOADED, ...options.loaded },
    topLevelInfo:
      options.without === undefined
        ? {}
        : { workspace: aWorkspace(options.without) },
  });
}

describe("the journals settings page, shown", () => {
  it("shows how journals are made, and how many days ahead", async () => {
    show();

    expect(await screen.findByRole("button", { name: "Save" })).toBeTruthy();
    expect(field("generationInAdvanceDaysForWeekly")).toHaveValue("3");
    expect(field("generationInAdvanceDaysForMonthly")).toHaveValue("1");
    expect(field("generationInAdvanceDaysForDaily")).toBeNull();
    expect(field("includeAspectsInNote")).toBeChecked();
    expect(field("includeGoalsInNote")).not.toBeChecked();
    expect(screen.queryByText("Writing Task Eisen")).toBeNull();
    expect(screen.getByText("Write about the week")).toBeTruthy();
  });

  it("asks of the writing tasks when they are made too", async () => {
    const { user } = show();

    await user.click(await approach("approach-both"));
    expect(await screen.findByText("Writing Task Eisen")).toBeTruthy();
    expect(field("writingTaskEisen")).toHaveValue(Eisen.IMPORTANT);
    expect(field("writingTaskDifficulty")).toHaveValue(Difficulty.EASY);
  });

  it("starts the writing tasks from how they are made now", async () => {
    show({
      loaded: {
        generationApproach: JournalGenerationApproach.BOTH_JOURNAL_AND_TASK,
        writingTaskGenParams: {
          eisen: Eisen.URGENT,
          difficulty: Difficulty.HARD,
        },
      },
    });

    expect(await screen.findByText("Writing Task Eisen")).toBeTruthy();
    expect(field("writingTaskEisen")).toHaveValue(Eisen.URGENT);
    expect(field("writingTaskDifficulty")).toHaveValue(Difficulty.HARD);
  });

  it("asks for no days ahead when nothing is made", async () => {
    const { user } = show();

    await user.click(await approach("approach-none"));
    await waitFor(() =>
      expect(field("generationInAdvanceDaysForWeekly")).toBeNull(),
    );
  });

  it("asks for the days ahead of a period once it is journaled", async () => {
    const { user } = show();

    await user.click(await screen.findByRole("button", { name: "Daily" }));
    expect(field("generationInAdvanceDaysForDaily")).toHaveValue("1");
  });

  it("stacks the fields on a phone", async () => {
    show({
      phone: true,
      loaded: {
        generationApproach: JournalGenerationApproach.BOTH_JOURNAL_AND_TASK,
      },
    });

    expect(await screen.findByText("Writing Task Eisen")).toBeTruthy();
    expect(field("generationInAdvanceDaysForWeekly")).toHaveValue("3");
  });

  it("asks nothing of the note without the life plan", async () => {
    show({ without: [WorkspaceFeature.LIFE_PLAN] });

    expect(await screen.findByRole("button", { name: "Save" })).toBeTruthy();
    expect(field("includeAspectsInNote")).toBeNull();
  });

  it("shows nothing without journals", async () => {
    show({ without: [WorkspaceFeature.JOURNALS] });

    await screen.findByRole("link", { name: "Close" });
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
  });

  it("says so when the settings are not there", async () => {
    renderRoute(page, {
      path: PATH,
      loader: () => {
        throw new Response("", { status: 404 });
      },
    });

    expect(
      await screen.findByText("Could not find the journals settings!"),
    ).toBeTruthy();
  });

  it("says so when the settings fail to load", async () => {
    renderRoute(page, {
      path: PATH,
      loader: () => {
        throw new Response("", { status: 500 });
      },
    });

    expect(
      await screen.findByText(
        "There was an error loading the journals settings! Please try again!",
      ),
    ).toBeTruthy();
  });
});
