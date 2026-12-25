import type { Timestamp } from "@jupiter/webapi-client";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { aHabit, aHabitOf } from "@jupiter/core/apps/habits/testing/habit";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import {
  itExplainsLoadErrors,
  recordPosts,
} from "@jupiter/core/testing/route-page";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";

import * as page from "~/routes/app/workspace/core/sync";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/core/sync";

const RUN = aHabit("1", "Run");
const READ = {
  ...aHabitOf("2", "Read", RecurringTaskPeriod.WEEKLY),
  name: "Read more",
  sync_pending_since: "2026-06-02T09:00:00Z" as Timestamp,
} as ReturnType<typeof aHabit>;
const WALK = {
  ...aHabit("3", "Walk"),
  is_key: true,
  sync_pending_since: "2026-06-01T09:00:00Z" as Timestamp,
};

function found() {
  apiClient.habits.habitFind.mockResolvedValue({
    entries: [RUN, READ, WALK].map((habit) => ({ habit })),
  } as never);
}

describe("what waits to be synced", () => {
  it("loads the habits edited since their tasks were made, oldest first", async () => {
    found();

    expect(await page.loader(loaderArgs(PATH))).toEqual({
      habits: [WALK, READ],
    });
  });

  it("syncs one habit", async () => {
    apiClient.habits.habitRegen.mockResolvedValue({} as never);

    const result = await page.action(
      actionArgs(PATH, { intent: "sync", refId: "2" }),
    );

    expect(apiClient.habits.habitRegen).toHaveBeenCalledWith({ ref_id: "2" });
    expect(result).toMatchObject({ theType: "no-error-no-data" });
  });

  it("syncs them all, oldest edit first", async () => {
    found();
    apiClient.habits.habitRegen.mockResolvedValue({} as never);

    await page.action(actionArgs(PATH, { intent: "sync-all" }));

    expect(apiClient.habits.habitRegen.mock.calls).toEqual([
      [{ ref_id: "3" }],
      [{ ref_id: "2" }],
    ]);
  });

  it("says what the WebAPI refused", async () => {
    apiClient.habits.habitRegen.mockRejectedValue(
      makeApiError(422, validationErrorBody("ref_id", "Gone")),
    );

    expect(
      await page.action(actionArgs(PATH, { intent: "sync", refId: "2" })),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});

describe("what waits to be synced, shown", () => {
  function show(habits: Array<object>) {
    const posts = recordPosts();
    renderRoute(page, {
      path: PATH,
      loaderData: { habits },
      action: posts.action,
    } as never);
    return posts;
  }

  it("lists each habit with what a sync changes, and a way to sync it", async () => {
    show([WALK, READ]);

    expect(
      (await screen.findByRole("link", { name: /Read more/u })).getAttribute(
        "href",
      ),
    ).toBe("/app/workspace/apps/habits/habits/2");
    expect(document.querySelector("[data-sync-changes='2']")!.textContent).toBe(
      "Name: Read → Read more",
    );
    expect(document.querySelector("[data-sync-changes='3']")!.textContent).toBe(
      "Key: no → yes",
    );
    expect(screen.getByRole("button", { name: "Sync Read more" })).toBeTruthy();
    expect(screen.getByRole("button", { name: "Sync all" })).toBeTruthy();
  });

  it("offers no Sync all for one habit", async () => {
    show([READ]);

    expect(
      await screen.findByRole("button", { name: "Sync Read more" }),
    ).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Sync all" })).toBeNull();
  });

  it("says when everything is in sync", async () => {
    show([]);

    expect(await screen.findByText("All Synced")).toBeTruthy();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error loading what waits to be synced!",
  });
});
