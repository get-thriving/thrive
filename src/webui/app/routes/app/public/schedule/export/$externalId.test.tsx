// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";

import { loader } from "~/routes/app/public/schedule/export/$externalId";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/public/schedule/export/ext";

function anExport() {
  const stream = { ref_id: "s", schedule_domain_ref_id: "d" };
  return {
    export: { name: "Family" },
    entries: [
      {
        schedule_stream: stream,
        schedule_event_in_day_entries: [
          {
            event: { ref_id: "e1", name: "Dentist" },
            time_event: {
              start_date: "2026-06-15",
              start_time_in_day: "09:30",
              duration_mins: 45,
            },
          },
        ],
        schedule_event_full_days_entries: [
          {
            event: { ref_id: "e2", name: "Trip" },
            time_event: { start_date: "2026-06-20", duration_days: 3 },
          },
        ],
      },
    ],
  };
}

describe("a schedule exported as a calendar", () => {
  it("is a calendar with each event of its streams", async () => {
    apiClient.schedule.scheduleExportLoadByExternalId.mockResolvedValue(
      anExport() as never,
    );

    const response = await loader(loaderArgs(PATH, { externalId: "ext" }));
    const ics = (await response.text()).replace(/\r\n /g, "");

    expect(response.headers.get("Content-Type")).toBe(
      "text/calendar; charset=utf-8",
    );
    expect(response.headers.get("Content-Disposition")).toBe(
      'inline; filename="schedule-export-ext.ics"',
    );
    expect(
      apiClient.schedule.scheduleExportLoadByExternalId,
    ).toHaveBeenCalledWith({
      external_id: "ext",
    });
    expect(ics).toContain("X-WR-CALNAME:Family");
    expect(ics).toContain("UID:in-day-d-s-e1@get-thriving.com");
    expect(ics).toContain("SUMMARY:Dentist");
    expect(ics).toContain("DTSTART:20260615T093000Z");
    expect(ics).toContain("DTEND:20260615T101500Z");
    expect(ics).toContain("UID:full-days-d-s-e2@get-thriving.com");
    expect(ics).toContain("DTSTART;VALUE=DATE:20260620");
    expect(ics).toContain("DTEND;VALUE=DATE:20260623");
  });

  it("is not there without an id", async () => {
    await expect(loader(loaderArgs(PATH, {}))).rejects.toMatchObject({
      status: 400,
    });
  });
});
