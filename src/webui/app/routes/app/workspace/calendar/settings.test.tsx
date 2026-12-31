import { screen } from "@testing-library/react";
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
import { expectPost, withSummaries } from "@jupiter/core/testing/route-cases";
import { aStream } from "@jupiter/core/apps/schedule/testing/schedule";
import { aSearchMatch } from "@jupiter/core/common/sub/search/testing/search-match";
import { NamedEntityTag, ScheduleStreamSource } from "@jupiter/webapi-client";

import * as page from "~/routes/app/workspace/calendar/settings";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/calendar/settings";

describe("the calendar settings", () => {
  it("loads the streams, the sync runs and the extra time zones", async () => {
    withSummaries([], { schedule_streams: [{ ref_id: "s" }] });
    apiClient.schedule.scheduleExternalSyncLoadRuns.mockResolvedValue({
      entries: [{ ref_id: "run" }],
    } as never);
    apiClient.calendar.calendarLoadSettings.mockResolvedValue({
      additional_timezones: ["Asia/Tokyo"],
    } as never);

    expect(await page.loader(loaderArgs(PATH))).toEqual({
      scheduleStreams: [{ ref_id: "s" }],
      entries: [{ ref_id: "run" }],
      additionalTimezones: ["Asia/Tokyo"],
    });
  });

  it("loads no streams when the summaries leave them out", async () => {
    withSummaries([], {});
    apiClient.schedule.scheduleExternalSyncLoadRuns.mockResolvedValue({
      entries: [],
    } as never);
    apiClient.calendar.calendarLoadSettings.mockResolvedValue({
      additional_timezones: [],
    } as never);

    expect(await page.loader(loaderArgs(PATH))).toMatchObject({
      scheduleStreams: [],
    });
  });

  it("syncs the streams picked, and stays", async () => {
    expect(
      await expectPost(page.action, {
        path: PATH,
        form: {
          intent: "sync",
          scheduleStreamRefIds: "s1,s2",
          syncEvenIfNotModified: "on",
        },
        calls: "schedule.scheduleExternalSyncDo",
        with: {
          sync_even_if_not_modified: true,
          filter_schedule_stream_ref_id: ["s1", "s2"],
        },
        to: null,
      }),
    ).toEqual({ theType: "no-error-no-data" });
  });

  it("syncs every stream when none is picked", async () => {
    await expectPost(page.action, {
      path: PATH,
      form: { intent: "sync", scheduleStreamRefIds: "" },
      calls: "schedule.scheduleExternalSyncDo",
      with: {
        sync_even_if_not_modified: false,
        filter_schedule_stream_ref_id: undefined,
      },
      to: null,
    });
  });

  it.each([
    ["Asia/Tokyo,UTC", ["Asia/Tokyo", "UTC"]],
    ["", []],
  ])("sets the extra time zones to %j, and stays", async (zones, value) => {
    await expectPost(page.action, {
      path: PATH,
      form: { intent: "row", row: "timezones", additionalTimezones: zones },
      calls: "calendar.calendarUpdateSettings",
      with: { additional_timezones: { should_change: true, value } },
      to: null,
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.calendar.calendarUpdateSettings.mockRejectedValue(
      makeApiError(
        422,
        validationErrorBody("additional_timezones", "Unknown zone"),
      ),
    );

    expect(
      await page.action(
        actionArgs(PATH, {
          intent: "row",
          row: "timezones",
          additionalTimezones: "Mars",
        }),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});

describe("the calendar settings, shown", () => {
  const OFFICE = {
    ...aStream("s1", "Office"),
    source: ScheduleStreamSource.EXTERNAL_ICAL,
  };
  const RUN = {
    ref_id: "r1",
    source: "cli",
    today: "2026-06-15",
    start_of_window: "2026-06-01",
    end_of_window: "2026-07-01",
    sync_even_if_not_modified: true,
    entity_records: [
      aSearchMatch({ entity_tag: NamedEntityTag.SCHEDULE_EVENT_IN_DAY })
        .summary,
    ],
    even_more_entity_records: true,
    per_stream_results: [
      { schedule_stream_ref_id: "s1", success: true },
      { schedule_stream_ref_id: "gone", success: false, error_msg: "Bad iCal" },
    ],
    created_time: "2026-06-15T09:00:00Z",
  };

  function show(entries: unknown[] = [RUN]) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: `${PATH}?date=2026-06-15`,
      pattern: PATH,
      loaderData: {
        scheduleStreams: [aStream("s0", "Personal"), OFFICE],
        entries,
        additionalTimezones: ["Europe/Lisbon"],
      },
      action: posts.action,
    });
    return { posts, ...rendered };
  }

  it("saves the other timezones as they change, with no Save", async () => {
    show();

    expect(
      await screen.findByRole("combobox", { name: "Other Timezones" }),
    ).toBeTruthy();
    expect(
      document.querySelector("[data-inline-row='timezones']"),
    ).not.toBeNull();
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
    expect(screen.getByText("Europe/Lisbon")).toBeTruthy();
  });

  it("syncs only the outside streams picked, forced if asked", async () => {
    const { posts, user } = show();

    await user.click(
      await screen.findByRole("combobox", { name: "Schedule Streams" }),
    );
    expect(screen.queryByRole("option", { name: "Personal" })).toBeNull();
    await user.click(screen.getByRole("option", { name: "Office" }));
    await user.keyboard("{Escape}");
    await user.click(screen.getByLabelText("Sync Even If Not Modified"));
    await user.click(screen.getByRole("button", { name: "Sync" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({
        intent: "sync",
        scheduleStreamRefIds: "s1",
        syncEvenIfNotModified: "on",
      });
  });

  it("lists the runs before, with what each synced", async () => {
    const { user } = show();

    await user.click(await screen.findByText(/and sync forced/u));

    expect(screen.getByText(/with 1\+ entities synced/u)).toBeTruthy();
    expect(screen.getByRole("link", { name: "Office" })).toHaveAttribute(
      "href",
      "/app/workspace/calendar/schedule/stream/s1",
    );
    expect(screen.getByRole("link", { name: "Archived Stream" })).toBeTruthy();
    expect(screen.getByText("Bad iCal")).toBeTruthy();
    expect(screen.getByText("Entities")).toBeTruthy();
  });

  it("lists a run that synced nothing, and was not forced", async () => {
    show([
      {
        ...RUN,
        sync_even_if_not_modified: false,
        entity_records: [],
        even_more_entity_records: false,
        per_stream_results: [],
      },
    ]);

    expect(await screen.findByText(/with 0 entities synced/u)).toBeTruthy();
    expect(screen.queryByText(/sync forced/u)).toBeNull();
    expect(screen.queryByText("Entities")).toBeNull();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error:
      "There was an error loading the calendar settings! Please try again!",
  });
});
