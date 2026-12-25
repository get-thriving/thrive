import { screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import {
  itExplainsLoadErrors,
  recordPosts,
} from "@jupiter/core/testing/route-page";
import { SyncTarget } from "@jupiter/webapi-client";
import { aSearchMatch } from "@jupiter/core/common/sub/search/testing/search-match";
import type { EntityId, EntityName, Timestamp } from "@jupiter/webapi-client";

import * as page from "~/routes/app/workspace/tools/stats";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/tools/stats";

describe("the stats tool", () => {
  it("loads what stats may be computed for and the past runs", async () => {
    apiClient.application.getSummaries.mockResolvedValue({
      habits: [],
    } as never);
    apiClient.stats.statsLoadRuns.mockResolvedValue({
      entries: [{ ref_id: "r" }],
    } as never);

    expect(await page.loader(loaderArgs(PATH))).toEqual({
      summaries: { habits: [] },
      loadRuns: [{ ref_id: "r" }],
    });
  });

  it("computes the stats for what was picked", async () => {
    apiClient.stats.statsDo.mockResolvedValue({} as never);

    expect(
      await page.action(
        actionArgs(PATH, {
          today: "2026-06-15",
          statsTargets: `${SyncTarget.HABITS},${SyncTarget.BIG_PLANS}`,
          filterHabitRefIds: "h",
          filterBigPlanRefIds: "",
          filterJournalRefIds: "j1,j2",
        }),
      ),
    ).toEqual({ theType: "no-error-no-data" });
    expect(apiClient.stats.statsDo).toHaveBeenCalledWith({
      stats_targets: [SyncTarget.HABITS, SyncTarget.BIG_PLANS],
      today: "2026-06-15",
      filter_habit_ref_ids: ["h"],
      filter_big_plan_ref_ids: undefined,
      filter_journal_ref_ids: ["j1", "j2"],
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.stats.statsDo.mockRejectedValue(
      makeApiError(422, validationErrorBody("today", "Not a date")),
    );

    expect(await page.action(actionArgs(PATH, { today: "x" }))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});

describe("the stats tool, shown", () => {
  const SUMMARIES = {
    habits: [{ ref_id: "5", name: "Run" }],
    big_plans: [{ ref_id: "7", name: "Move house" }],
    journals_last_year: [{ ref_id: "9", name: "June" }],
  };

  it("lists each run, with what it updated", async () => {
    renderRoute(page, {
      path: PATH,
      loaderData: {
        summaries: SUMMARIES,
        loadRuns: [
          {
            ref_id: "r" as EntityId,
            version: 1,
            archived: false,
            created_time: "2026-06-14T09:00:00Z" as Timestamp,
            last_modified_time: "2026-06-14T09:00:00Z" as Timestamp,
            name: "Run" as EntityName,
            stats_log_ref_id: "1",
            source: "cron",
            stats_targets: [SyncTarget.HABITS],
            opened: true,
            entity_records: [
              aSearchMatch({ name: "Walk" as EntityName }).summary,
            ],
          },
        ],
      },
    });

    expect(await screen.findByText(/with 1 entities updated/)).toBeTruthy();
    expect(screen.getByText("Walk")).toBeTruthy();
  });

  it("computes the stats of the targets picked, for only what was picked", async () => {
    const posts = recordPosts();
    const { user } = renderRoute(page, {
      path: PATH,
      loaderData: { summaries: SUMMARIES, loadRuns: [] },
      action: posts.action,
    });

    await user.click(
      await screen.findByRole("combobox", { name: "Stats Targets" }),
    );
    await user.click(
      within(screen.getByRole("listbox")).getByRole("option", {
        name: "Habits",
      }),
    );
    await user.keyboard("{Escape}");
    await user.click(screen.getByText("Advanced Options & Filtering"));
    for (const [box, option] of [
      ["Generate Only For Habits", "Run"],
      ["Generate Only For Big Plans", "Move house"],
      ["Generate Only For Journals", "June"],
    ]) {
      await user.click(await screen.findByRole("combobox", { name: box }));
      await user.click(await screen.findByRole("option", { name: option }));
    }
    await user.click(screen.getByRole("button", { name: "Compute Stats" }));

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "update",
        statsTargets: SyncTarget.HABITS,
        filterHabitRefIds: "5",
        filterBigPlanRefIds: "7",
        filterJournalRefIds: "9",
      });
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error computing stats! Please try again!",
  });
});
