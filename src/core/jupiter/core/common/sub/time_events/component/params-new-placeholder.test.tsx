import type { ADate } from "@jupiter/webapi-client";
import { render, screen } from "@testing-library/react";
import { createMemoryRouter, RouterProvider } from "react-router";
import { describe, expect, it } from "vitest";

import { TimeEventParamsNewPlaceholder } from "#/core/common/sub/time_events/component/params-new-placeholder";
import { Providers } from "#/core/testing/render";

const NEW = "/app/workspace/calendar/schedule/event-in-day/new";
const SOURCE =
  "sourceStartDate=2026-06-15&sourceStartTimeInDay=23:00&sourceDurationMins=";

function show(entry: string, daysToTheLeft = 2, date = "2026-06-15") {
  const router = createMemoryRouter(
    [
      {
        path: "*",
        element: (
          <Providers>
            <p>page</p>
            <TimeEventParamsNewPlaceholder
              daysToTheLeft={daysToTheLeft}
              date={date as ADate}
              deltaHour={0}
            />
          </Providers>
        ),
      },
    ],
    { initialEntries: [entry] },
  );
  render(<RouterProvider router={router} />);
}

function outlines(): number {
  return document.querySelectorAll(".MuiBox-root").length;
}

describe("TimeEventParamsNewPlaceholder", () => {
  it("outlines where the event being made goes", async () => {
    show(`${NEW}?${SOURCE}30`);

    await screen.findByText("page");
    expect(outlines()).toBe(1);
  });

  it("goes on into the days after, as far as they are shown", async () => {
    show(`${NEW}?${SOURCE}${26 * 60}`);
    await screen.findByText("page");
    expect(outlines()).toBe(3);
  });

  it("stops at the last day shown", async () => {
    show(`${NEW}?${SOURCE}${26 * 60}`, 0);
    await screen.findByText("page");
    expect(outlines()).toBe(1);
  });

  it("outlines nothing on another day", async () => {
    show(`${NEW}?${SOURCE}30`, 2, "2026-06-16");
    await screen.findByText("page");
    expect(outlines()).toBe(0);
  });

  it("outlines nothing outside of making an event", async () => {
    show(`/app/workspace/calendar?${SOURCE}30`);
    await screen.findByText("page");
    expect(outlines()).toBe(0);
  });

  it("outlines nothing without the time of the event being made", async () => {
    show(NEW);
    await screen.findByText("page");
    expect(outlines()).toBe(0);
  });
});
