import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import { itExplainsLoadErrors } from "@jupiter/core/testing/route-page";

import * as page from "~/routes/app/workspace/calendar/schedule/export";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

describe("the schedule exports list", () => {
  it("loads the exports that are not archived", async () => {
    apiClient.schedule.scheduleExportFind.mockResolvedValue({
      entries: [{ schedule_export: { ref_id: "x" } }],
    } as never);

    expect(
      await page.loader(loaderArgs("/app/workspace/calendar/schedule/export")),
    ).toEqual({
      entries: [{ schedule_export: { ref_id: "x" } }],
    });
    expect(apiClient.schedule.scheduleExportFind).toHaveBeenCalledWith({
      include_notes: false,
      include_tags: false,
      allow_archived: false,
    });
  });
});

describe("the schedule exports list, shown", () => {
  const LIST = "/app/workspace/calendar/schedule/export";

  it("links each export, and a new one, keeping the calendar's query", async () => {
    renderRoute(page, {
      path: `${LIST}?date=2026-06-15`,
      pattern: LIST,
      loaderData: {
        entries: [{ schedule_export: { ref_id: "x", name: "Work calendar" } }],
      },
    });

    expect(
      await screen.findByRole("link", { name: /Work calendar/u }),
    ).toHaveAttribute("href", `${LIST}/x?date=2026-06-15`);
    expect(
      screen
        .getAllByRole("link")
        .some(
          (link) => link.getAttribute("href") === `${LIST}/new?date=2026-06-15`,
        ),
    ).toBe(true);
  });

  itExplainsLoadErrors(page, {
    path: LIST,
    error: "There was an error loading calendar exports!",
  });
});
