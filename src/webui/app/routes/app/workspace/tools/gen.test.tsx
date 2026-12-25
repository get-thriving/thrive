import { screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import {
  itExplainsLoadErrors,
  recordPosts,
} from "@jupiter/core/testing/route-page";
import { RecurringTaskPeriod, SyncTarget } from "@jupiter/webapi-client";
import { aSearchMatch } from "@jupiter/core/common/sub/search/testing/search-match";
import type {
  ADate,
  EntityId,
  EntityName,
  Timestamp,
} from "@jupiter/webapi-client";

import * as page from "~/routes/app/workspace/tools/gen";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/tools/gen";

describe("the task generation tool", () => {
  it("loads what tasks may be made for and the past runs", async () => {
    apiClient.application.getSummaries.mockResolvedValue({
      habits: [],
    } as never);
    apiClient.gen.genLoadRuns.mockResolvedValue({ entries: [] } as never);

    expect(await page.loader(loaderArgs(PATH))).toEqual({
      summaries: { habits: [] },
      loadRuns: { entries: [] },
    });
    expect(apiClient.application.getSummaries).toHaveBeenCalledWith({
      include_aspects: true,
      include_habits: true,
      include_chores: true,
      include_metrics: true,
      include_persons: true,
    });
  });

  it("makes the tasks for what was picked", async () => {
    apiClient.gen.genDo.mockResolvedValue({} as never);

    expect(
      await page.action(
        actionArgs(PATH, {
          gen_even_if_not_modified: "on",
          today: "2026-06-15",
          gen_targets: SyncTarget.HABITS,
          period: `${RecurringTaskPeriod.DAILY},${RecurringTaskPeriod.WEEKLY}`,
          filter_aspect_ref_ids: "",
          filter_habit_ref_ids: "h1,h2",
          filter_chore_ref_ids: "",
          filter_metric_ref_ids: "",
          filter_person_ref_ids: "",
        }),
      ),
    ).toEqual({ theType: "no-error-no-data" });
    expect(apiClient.gen.genDo).toHaveBeenCalledWith({
      gen_even_if_not_modified: true,
      today: "2026-06-15",
      gen_targets: [SyncTarget.HABITS],
      period: [RecurringTaskPeriod.DAILY, RecurringTaskPeriod.WEEKLY],
      filter_aspect_ref_ids: undefined,
      filter_habit_ref_ids: ["h1", "h2"],
      filter_chore_ref_ids: undefined,
      filter_metric_ref_ids: undefined,
      filter_person_ref_ids: undefined,
    });
  });

  it("makes them for today and everything when nothing is picked", async () => {
    apiClient.gen.genDo.mockResolvedValue({} as never);

    await page.action(actionArgs(PATH, { today: "" }));

    expect(apiClient.gen.genDo).toHaveBeenCalledWith({
      gen_even_if_not_modified: false,
      today: undefined,
      gen_targets: undefined,
      period: undefined,
      filter_aspect_ref_ids: undefined,
      filter_habit_ref_ids: undefined,
      filter_chore_ref_ids: undefined,
      filter_metric_ref_ids: undefined,
      filter_person_ref_ids: undefined,
    });
  });
});

describe("the task generation tool, shown", () => {
  const SUMMARIES = {
    aspects: [],
    habits: [{ ref_id: "5", name: "Run" }],
    chores: [{ ref_id: "6", name: "Dishes" }],
    metrics: [{ ref_id: "7", name: "Weight", icon: "⚖️" }],
    persons: [{ ref_id: "8", name: "Ann" }],
  };

  function aRun(overrides: Record<string, unknown> = {}) {
    return {
      ref_id: "r" as EntityId,
      version: 1,
      archived: false,
      created_time: "2026-06-14T09:00:00Z" as Timestamp,
      last_modified_time: "2026-06-14T09:00:00Z" as Timestamp,
      name: "Run" as EntityName,
      gen_log_ref_id: "1",
      source: "cron",
      gen_even_if_not_modified: false,
      today: "2026-06-14" as ADate,
      gen_targets: [SyncTarget.HABITS],
      opened: true,
      entity_created_records: [],
      entity_updated_records: [],
      entity_removed_records: [],
      ...overrides,
    };
  }

  it("lists each run, with what it made, changed and removed", async () => {
    renderRoute(page, {
      path: PATH,
      loaderData: {
        summaries: SUMMARIES,
        loadRuns: {
          entries: [
            aRun({
              gen_even_if_not_modified: true,
              period: [RecurringTaskPeriod.DAILY],
              filter_habit_ref_ids: ["5"],
              entity_created_records: [
                aSearchMatch({ name: "Made" as EntityName }).summary,
              ],
              entity_updated_records: [
                aSearchMatch({ name: "Changed" as EntityName }).summary,
              ],
              entity_removed_records: [
                aSearchMatch({ name: "Gone" as EntityName }).summary,
              ],
            }),
            aRun({ ref_id: "s" as EntityId }),
          ],
        },
      },
    });

    expect(
      await screen.findByText(
        /with 1 entities created, 1 entities updated, and 1 entities removed/,
      ),
    ).toBeTruthy();
    expect(screen.getByText(/with 0 entities created/)).toBeTruthy();
    for (const name of ["Made", "Changed", "Gone"]) {
      expect(screen.getByText(name)).toBeTruthy();
    }
    expect(screen.getByText("✅", { exact: false })).toBeTruthy();
    const habits = screen.getAllByText(/Filter habits ref ids/);
    expect(habits[0].textContent).toBe("Filter habits ref ids: 5");
    expect(within(habits[1]).getByText("All")).toBeTruthy();
  });

  it("makes the tasks for only what was picked", async () => {
    const posts = recordPosts();
    const { user } = renderRoute(page, {
      path: PATH,
      loaderData: { summaries: SUMMARIES, loadRuns: { entries: [] } },
      action: posts.action,
    });

    await user.click(await screen.findByText("Advanced Options & Filtering"));
    await user.click(screen.getByLabelText("Generate Even If Not Modified"));
    for (const [box, option] of [
      ["Generate Only For Habits", "Run"],
      ["Generate Only For Chores", "Dishes"],
      ["Generate Only For Metrics", "⚖️ Weight"],
      ["Generate Only For Persons", "Ann"],
    ]) {
      await user.click(await screen.findByRole("combobox", { name: box }));
      await user.click(await screen.findByRole("option", { name: option }));
    }
    await user.click(screen.getByRole("button", { name: "Generate" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({
        intent: "update",
        today: "2026-06-15",
        gen_even_if_not_modified: "on",
        filter_habit_ref_ids: "5",
        filter_chore_ref_ids: "6",
        filter_metric_ref_ids: "7",
        filter_person_ref_ids: "8",
      });
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error generating tasks! Please try again!",
  });
});
