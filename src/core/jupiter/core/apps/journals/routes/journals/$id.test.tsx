import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { EntityName } from "@jupiter/webapi-client";
import { RecurringTaskPeriod, WorkspaceFeature } from "@jupiter/webapi-client";

import { makeApiError } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import { expectPost, publishPosts } from "#/core/testing/route-cases";
import { aJournal } from "#/core/apps/journals/testing/journal";
import { aReport } from "#/core/report/testing/report";
import { aTimePlan } from "#/core/apps/time_plans/testing/time-plan";
import { anAccessStatus } from "#/core/common/sub/access/testing/access-status";
import { aNote } from "#/core/common/sub/notes/testing/note";
import { aWorkspace } from "#/core/workspaces/testing/workspace";
import * as page from "#/core/apps/journals/routes/journals/$id";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/journals/1";
const PARAMS = { id: "1" };

function withJournal(closed: WorkspaceFeature[]) {
  apiClient.application.getSummaries.mockResolvedValue({
    workspace: aWorkspace(closed),
    aspects: [{ ref_id: "a" }],
    goals: null,
  } as never);
  apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);
  apiClient.journals.journalLoad.mockResolvedValue({
    journal: {
      ref_id: "1",
      right_now: "2026-06-15",
      period: RecurringTaskPeriod.WEEKLY,
    },
    journal_stats: {},
    sub_period_journals: [],
    tags: [],
  } as never);
}

describe("the journal page", () => {
  it("loads the journal and the time plan of its period", async () => {
    withJournal([]);
    apiClient.timePlans.timePlanLoadForTimeDateAndPeriod.mockResolvedValue({
      time_plan: { ref_id: "9" },
      sub_period_time_plans: [{ ref_id: "8" }],
    } as never);

    const data = await page.loader(loaderArgs(PATH, PARAMS));

    expect(
      apiClient.timePlans.timePlanLoadForTimeDateAndPeriod,
    ).toHaveBeenCalledWith(
      expect.objectContaining({
        right_now: "2026-06-15",
        period: RecurringTaskPeriod.WEEKLY,
      }),
    );
    expect(data).toMatchObject({
      journal: { ref_id: "1" },
      allAspects: [{ ref_id: "a" }],
      allGoals: undefined,
      timePlan: { ref_id: "9" },
      subTimePlans: [{ ref_id: "8" }],
      publishEntity: null,
      accessStatus: null,
    });
  });

  it("has no time plans when the workspace has none", async () => {
    withJournal([WorkspaceFeature.TIME_PLANS]);

    const data = await page.loader(loaderArgs(PATH, PARAMS));

    expect(
      apiClient.timePlans.timePlanLoadForTimeDateAndPeriod,
    ).not.toHaveBeenCalled();
    expect(data).toMatchObject({ timePlan: undefined, subTimePlans: [] });
  });

  it("is not found for a journal that is not there", async () => {
    withJournal([]);
    apiClient.journals.journalLoad.mockRejectedValue(makeApiError(404));

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it("moves the journal to another time", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: {
        intent: "change-time-config",
        rightNow: "2026-06-22",
        period: RecurringTaskPeriod.DAILY,
      },
      calls: "journals.journalChangeTimeConfig",
      with: {
        ref_id: "1",
        right_now: { should_change: true, value: "2026-06-22" },
        period: { should_change: true, value: RecurringTaskPeriod.DAILY },
      },
      to: PATH,
    });
  });

  it.each([
    ["refresh-stats", "journalRefreshStats", PATH],
    ["archive", "journalArchive", "/app/workspace/apps/journals"],
    ["remove", "journalRemove", "/app/workspace/apps/journals"],
  ])("does %s", async (intent, method, to) => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent },
      calls: `journals.${method}`,
      with: { ref_id: "1" },
      to,
    });
  });

  it.each(publishPosts(PATH, PARAMS))("does %s", async (_, post) => {
    await expectPost(page.action, post);
  });
});

describe("the journal page, shown", () => {
  const PATTERN = "/app/workspace/apps/journals/:id";

  function show(
    options: { loaded?: object; without?: WorkspaceFeature[] } = {},
  ) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      pattern: PATTERN,
      loaderData: {
        allAspects: [],
        allGoals: [],
        journal: aJournal("1"),
        journalStats: { report: aReport() },
        note: aNote(),
        writingTask: null,
        subPeriodJournals: [
          aJournal("2", {
            period: RecurringTaskPeriod.DAILY,
            name: "Daily journal" as EntityName,
          }),
        ],
        timePlan: aTimePlan("5"),
        subTimePlans: [],
        tags: [],
        allTags: [],
        publishEntity: null,
        owner: { ref_id: "1", name: "Ada" },
        accessStatus: anAccessStatus("Journal:std:1"),
        ...options.loaded,
      },
      action: posts.action,
      topLevelInfo:
        options.without === undefined
          ? {}
          : { workspace: aWorkspace(options.without) },
    });
    return { ...rendered, posts };
  }

  it("shows the journal, its report, the others of its period and its time plan", async () => {
    show();

    expect(await screen.findByText("Report")).toBeTruthy();
    expect(screen.getByText("Other Journals in this Period")).toBeTruthy();
    expect(screen.getByText(/Daily journal/u)).toBeTruthy();
    expect(screen.getByText("Time Plans in this Period")).toBeTruthy();
    expect(screen.getByText(/Weekly plan for 2026 W25/u)).toBeTruthy();
  });

  it("shows the time plans of the period with none for the period itself", async () => {
    show({
      loaded: {
        timePlan: undefined,
        subTimePlans: [
          aTimePlan("6", {
            period: RecurringTaskPeriod.DAILY,
            name: "Daily plan" as EntityName,
          }),
        ],
      },
    });

    expect(await screen.findByText(/Daily plan/u)).toBeTruthy();
  });

  it("leaves out the time plans when the workspace has none", async () => {
    show({ without: [WorkspaceFeature.TIME_PLANS] });

    await screen.findByText("Report");
    expect(screen.queryByText("Time Plans in this Period")).toBeNull();
  });

  it("moves the journal to another time", async () => {
    const { user, posts } = show();

    await user.click(
      await screen.findByRole("button", { name: "Change Time Config" }),
    );

    await expect
      .poll(() => posts.last())
      .toMatchObject({ intent: "change-time-config" });
  });

  it("changes nothing for someone who may only read it", async () => {
    show({ loaded: { accessStatus: null } });

    expect(
      await screen.findByRole("button", { name: "Change Time Config" }),
    ).toBeDisabled();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find journal #1!",
    error: "There was an error loading journal #1! Please try again!",
  });
});
