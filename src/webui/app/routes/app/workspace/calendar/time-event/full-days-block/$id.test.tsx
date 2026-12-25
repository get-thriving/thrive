import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import { itExplainsLoadErrors } from "@jupiter/core/testing/route-page";
import { locationOf } from "@jupiter/core/testing/route-cases";
import { aFullDaysBlock } from "@jupiter/core/common/sub/time_events/testing/full-days-entry";
import { OccasionKind, type EntityLink } from "@jupiter/webapi-client";

import * as page from "~/routes/app/workspace/calendar/time-event/full-days-block/$id";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH =
  "/app/workspace/calendar/time-event/full-days-block/b?date=2026-06-15";
const PARAMS = { id: "b" };

describe("a full days block on the calendar", () => {
  it("loads the block and what it comes from", async () => {
    apiClient.timeEvents.timeEventFullDaysBlockLoad.mockResolvedValue({
      full_days_block: { ref_id: "b" },
      person: { ref_id: "p" },
      occasion: { ref_id: "o" },
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      fullDaysBlock: { ref_id: "b" },
      person: { ref_id: "p" },
      occasion: { ref_id: "o" },
      vacation: undefined,
    });
    expect(
      apiClient.timeEvents.timeEventFullDaysBlockLoad,
    ).toHaveBeenCalledWith({
      ref_id: "b",
      allow_archived: true,
    });
  });

  it("is not found for a block that is not there", async () => {
    apiClient.timeEvents.timeEventFullDaysBlockLoad.mockRejectedValue(
      makeApiError(404),
    );

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it("goes back to the calendar on any post", async () => {
    expect(locationOf(await page.action(actionArgs(PATH, {}, PARAMS)))).toBe(
      "/app/workspace/calendar?date=2026-06-15",
    );
  });
});

describe("a full days block on the calendar, shown", () => {
  const PATTERN = "/app/workspace/calendar/time-event/full-days-block/:id";

  function show(owner: string, data: Record<string, unknown> = {}) {
    return renderRoute(page, {
      path: PATH,
      pattern: PATTERN,
      loaderData: {
        fullDaysBlock: aFullDaysBlock({
          owner: owner as EntityLink,
          start_date: "2026-06-15" as never,
          duration_days: 3,
        }),
        scheduleEvent: null,
        person: null,
        contact: null,
        occasion: null,
        vacation: null,
        bigPlanMilestone: null,
        bigPlan: null,
        ...data,
      },
    });
  }

  it.each([
    [
      "an event",
      "ScheduleEventFullDays:std:5",
      { scheduleEvent: { name: "Conference" } },
      "Conference",
    ],
    ["a vacation", "Vacation:std:4", { vacation: { name: "Beach" } }, "Beach"],
    [
      "a milestone",
      "BigPlanMilestone:std:6",
      {
        bigPlanMilestone: { name: "Launch" },
        bigPlan: { ref_id: "2", name: "Ship" },
      },
      "Launch",
    ],
    [
      "an occasion",
      "Occasion:std:7",
      {
        contact: { name: "Ann" },
        occasion: { kind: OccasionKind.BIRTHDAY, name: "Birthday" },
        person: { ref_id: "8", name: "Ann" },
      },
      "Ann's Birthday on '26'",
    ],
  ])(
    "names the block for %s, and only shows when it is",
    async (_, owner, data, name) => {
      show(owner, data);

      expect(await screen.findByDisplayValue(name)).toBeTruthy();
      expect(screen.getByDisplayValue("2026-06-15")).toBeDisabled();
      expect(
        screen.getByRole("spinbutton", { name: "Duration (Days)" }),
      ).toHaveValue(3);
      expect(screen.getByRole("button", { name: "3d" })).toBeDisabled();
    },
  );

  it("fails for a block of what it does not know", async () => {
    show("Habit:std:3");

    expect(
      await screen.findByText(
        "There was an error loading time event full days block #b! Please try again!",
      ),
    ).toBeTruthy();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find time event full days block #b!",
    error:
      "There was an error loading time event full days block #b! Please try again!",
  });
});
