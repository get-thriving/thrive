import { screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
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

import * as page from "~/routes/app/workspace/tools/gc";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/tools/gc";

describe("the garbage collection tool", () => {
  it("lists the past runs", async () => {
    apiClient.gc.gCLoadRuns.mockResolvedValue({
      entries: [{ ref_id: "r" }],
    } as never);

    expect(await page.loader(loaderArgs(PATH))).toEqual([{ ref_id: "r" }]);
  });

  it.each([
    [
      `${SyncTarget.CHORES},${SyncTarget.HABITS}`,
      [SyncTarget.CHORES, SyncTarget.HABITS],
    ],
    ["", undefined],
  ])("collects the garbage of %j", async (gcTargets, sent) => {
    apiClient.gc.gCDo.mockResolvedValue({} as never);

    expect(await page.action(actionArgs(PATH, { gcTargets }))).toEqual({
      theType: "no-error-no-data",
    });
    expect(apiClient.gc.gCDo).toHaveBeenCalledWith({ gc_targets: sent });
  });

  it("refuses what is not a target", async () => {
    await expect(
      page.action(actionArgs(PATH, { gcTargets: "nope" })),
    ).rejects.toMatchObject({
      status: 400,
    });
  });
});

describe("the garbage collection tool, shown", () => {
  it("lists each run, with what it archived", async () => {
    renderRoute(page, {
      path: PATH,
      loaderData: [
        {
          ref_id: "r" as EntityId,
          version: 1,
          archived: false,
          created_time: "2026-06-14T09:00:00Z" as Timestamp,
          last_modified_time: "2026-06-14T09:00:00Z" as Timestamp,
          name: "Run" as EntityName,
          gc_log_ref_id: "1",
          source: "cron",
          gc_targets: [SyncTarget.CHORES, SyncTarget.HABITS],
          opened: true,
          entity_records: [
            aSearchMatch({ name: "Walk" as EntityName }).summary,
            aSearchMatch({
              ref_id: "5" as EntityId,
              name: "Read" as EntityName,
            }).summary,
          ],
        },
      ],
    });

    expect(await screen.findByText(/with 2 entities archived/)).toBeTruthy();
    expect(screen.getByText("cron")).toBeTruthy();
    expect(screen.getByText("Walk")).toBeTruthy();
    expect(screen.getByText("Read")).toBeTruthy();
  });

  it("collects the garbage of the targets picked", async () => {
    const posts = recordPosts();
    const { user } = renderRoute(page, {
      path: PATH,
      loaderData: [],
      action: posts.action,
    });

    await user.click(
      await screen.findByRole("combobox", { name: "Garbage Collect Targets" }),
    );
    const options = within(screen.getByRole("listbox"));
    await user.click(options.getByRole("option", { name: "Chores" }));
    await user.click(options.getByRole("option", { name: "Habits" }));
    await user.keyboard("{Escape}");
    await user.click(screen.getByRole("button", { name: "Garbage Collect" }));

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "update",
        gcTargets: `${SyncTarget.CHORES},${SyncTarget.HABITS}`,
      });
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error garbage collecting! Please try again!",
  });
});
