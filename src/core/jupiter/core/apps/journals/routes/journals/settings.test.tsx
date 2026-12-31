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
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { recordPosts } from "#/core/testing/route-page";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";
import { aWorkspace } from "#/core/workspaces/testing/workspace";
import * as page from "#/core/apps/journals/routes/journals/settings";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/journals/settings";

// Journals of a week and a month, the week's made three days ahead.
const SETTINGS = {
  periods: [RecurringTaskPeriod.WEEKLY, RecurringTaskPeriod.MONTHLY],
  generation_approach: JournalGenerationApproach.ONLY_JOURNAL,
  generation_in_advance_days: { [RecurringTaskPeriod.WEEKLY]: 3 },
  writing_task_gen_params: null,
  writing_task_scheduling_params: null,
  include_aspects_in_note: true,
  include_goals_in_note: false,
  writing_tasks: [anInboxTask("1", { name: "Write about the week" } as never)],
};

describe("the journal settings", () => {
  it("loads the settings", async () => {
    apiClient.journals.journalLoadSettings.mockResolvedValue(SETTINGS as never);

    expect(await page.loader(loaderArgs(PATH))).toEqual({
      settings: SETTINGS,
      writingTasks: SETTINGS.writing_tasks,
    });
  });

  it("saves a row through the update, from the settings as they are", async () => {
    apiClient.journals.journalLoadSettings.mockResolvedValue(SETTINGS as never);
    apiClient.journals.journalUpdateSettings.mockResolvedValue({} as never);

    const result = await page.action(
      actionArgs(PATH, {
        intent: "row",
        row: "periods",
        periods: RecurringTaskPeriod.WEEKLY,
      }),
    );

    expect(apiClient.journals.journalUpdateSettings).toHaveBeenCalledWith(
      expect.objectContaining({
        periods: { should_change: true, value: [RecurringTaskPeriod.WEEKLY] },
        generation_in_advance_days: {
          should_change: true,
          value: { [RecurringTaskPeriod.WEEKLY]: 3 },
        },
        generation_approach: { should_change: false },
      }),
    );
    expect(result).toMatchObject({ theType: "no-error-no-data" });
  });

  it("makes the journals again, and stays", async () => {
    apiClient.journals.journalRegen.mockResolvedValue({} as never);

    expect(
      await page.action(actionArgs(PATH, { intent: "regen" })),
    ).toMatchObject({ theType: "no-error-no-data" });
    expect(apiClient.journals.journalRegen).toHaveBeenCalledWith({});
  });
});

function field(name: string): HTMLInputElement {
  return document.querySelector(`input[name="${name}"]`) as HTMLInputElement;
}

const days = (period: string) =>
  document.getElementById(`days-in-advance-${period}`) as HTMLInputElement;

function show(
  options: {
    loaded?: object;
    without?: WorkspaceFeature[];
    phone?: boolean;
  } = {},
) {
  const posts = recordPosts();
  const rendered = renderRoute(page, {
    path: PATH,
    phone: options.phone,
    loaderData: {
      settings: { ...SETTINGS, ...options.loaded },
      writingTasks: SETTINGS.writing_tasks,
    },
    action: posts.action,
    topLevelInfo:
      options.without === undefined
        ? {}
        : { workspace: aWorkspace(options.without) },
  });
  return { ...rendered, posts };
}

async function approach(id: string): Promise<HTMLElement> {
  await screen.findByRole("button", { name: "Regen" });
  return document.getElementById(id) as HTMLElement;
}

describe("the journals settings page, shown", () => {
  it("shows how journals are made, and how many days ahead, with no Save", async () => {
    show();

    expect(await screen.findByRole("button", { name: "Regen" })).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
    expect(days("weekly")).toHaveValue(3);
    expect(days("monthly")).toHaveValue(1);
    expect(days("daily")).toBeNull();
    expect(field("includeAspectsInNote")).toBeChecked();
    expect(field("includeGoalsInNote")).not.toBeChecked();
    expect(screen.queryByText("Writing Task Eisen")).toBeNull();
    expect(screen.getByText("Write about the week")).toBeTruthy();
  });

  it("saves the approach as its row, and asks of the writing tasks", async () => {
    const { user, posts } = show();

    await user.click(await approach("approach-both"));

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "row",
        row: "approach",
        generationApproach: JournalGenerationApproach.BOTH_JOURNAL_AND_TASK,
      });
    expect(await screen.findByText("Writing Task Eisen")).toBeTruthy();
    expect(field("writingTaskEisen")).toHaveValue(Eisen.IMPORTANT);
    expect(field("writingTaskDifficulty")).toHaveValue(Difficulty.EASY);
  });

  it("starts the writing tasks from how they are made now", async () => {
    show({
      loaded: {
        generation_approach: JournalGenerationApproach.BOTH_JOURNAL_AND_TASK,
        writing_task_gen_params: {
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
    await waitFor(() => expect(days("weekly")).toBeNull());
  });

  it("saves a period journaled as its row, and asks for its days ahead", async () => {
    const { user, posts } = show();

    await user.click(await screen.findByRole("button", { name: "Daily" }));

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "row",
        row: "periods",
        periods: "weekly,monthly,daily",
      });
    expect(days("daily")).toHaveValue(1);
  });

  it("saves the days ahead once typing stops", async () => {
    const { user, posts } = show();

    const weekly = await screen.findByLabelText("For Weekly");
    await user.clear(weekly);
    await user.type(weekly, "5");

    await expect
      .poll(() => posts.last(), { timeout: 3000 })
      .toMatchObject({
        intent: "row",
        row: "days-in-advance",
        daysInAdvanceWeekly: "5",
      });
  });

  it("saves a switch of the note as its row", async () => {
    const { user, posts } = show();

    await screen.findByRole("button", { name: "Regen" });
    await user.click(field("includeGoalsInNote"));

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "goals", include: "true" });
  });

  it("stacks the fields on a phone", async () => {
    show({
      phone: true,
      loaded: {
        generation_approach: JournalGenerationApproach.BOTH_JOURNAL_AND_TASK,
      },
    });

    expect(await screen.findByText("Writing Task Eisen")).toBeTruthy();
    expect(days("weekly")).toHaveValue(3);
  });

  it("asks nothing of the note without the life plan", async () => {
    show({ without: [WorkspaceFeature.LIFE_PLAN] });

    expect(await screen.findByRole("button", { name: "Regen" })).toBeTruthy();
    expect(field("includeAspectsInNote")).toBeNull();
  });

  it("shows nothing without journals", async () => {
    show({ without: [WorkspaceFeature.JOURNALS] });

    await screen.findByRole("link", { name: "Close" });
    expect(screen.queryByRole("button", { name: "Regen" })).toBeNull();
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
