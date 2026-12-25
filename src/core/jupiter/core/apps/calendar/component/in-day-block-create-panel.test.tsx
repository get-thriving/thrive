import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { InDayBlockCreatePanel } from "#/core/apps/calendar/component/in-day-block-create-panel";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { renderWithProviders } from "#/core/testing/render";
import { recordPosts } from "#/core/testing/route-page";

const PAGE = "/app/workspace/calendar/time-event/in-day-block/new-for-habit";

function show(query = "", archived = false) {
  const posts = recordPosts();
  const rendered = renderWithProviders(
    <InDayBlockCreatePanel name="Walk" archived={archived} />,
    {
      path: `${PAGE}?habitRefId=5${query}`,
      pattern: PAGE,
      // A leaf panel puts its first card's actions in its column's header.
      handle: { displayType: DisplayType.LEAF, label: "New time event" },
      action: posts.action,
    },
  );
  return { posts, ...rendered };
}

function box(name: string): HTMLInputElement {
  return document.querySelector<HTMLInputElement>(`input[name='${name}']`)!;
}

describe("InDayBlockCreatePanel", () => {
  it("makes a block of an hour from now for what it is for", async () => {
    const { posts, user } = show();

    expect(screen.getByDisplayValue("Walk")).toHaveAttribute("readonly");
    expect(box("startDate").value).toMatch(/^\d{4}-\d{2}-\d{2}$/u);
    expect(box("startTimeInDay").value).toMatch(/^\d{2}:\d{2}$/u);
    await user.click(screen.getByRole("button", { name: "Create" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({
        intent: "create",
        userTimezone: "UTC",
        durationMins: "60",
      });
  });

  it("starts where the calendar slot it was opened from starts", async () => {
    const { posts, user } = show(
      "&sourceStartDate=2026-06-16&sourceStartTimeInDay=09:30&sourceDurationMins=30",
    );

    expect(await screen.findByDisplayValue("2026-06-16")).toBeTruthy();
    expect(box("startTimeInDay").value).toBe("09:30");
    await user.click(screen.getByRole("button", { name: "Create" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({
        startDate: "2026-06-16",
        startTimeInDay: "09:30",
        durationMins: "30",
      });
  });

  it("takes the dates and times one types", async () => {
    const { posts, user } = show();

    await user.clear(box("startDate"));
    await user.type(box("startDate"), "2026-07-01");
    await user.clear(box("startTimeInDay"));
    await user.type(box("startTimeInDay"), "14:00");
    await user.click(screen.getByRole("button", { name: "Create" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({
        startDate: "2026-07-01",
        startTimeInDay: "14:00",
      });
  });

  it("leaves the start alone when the slot has a date but no time", () => {
    show("&sourceStartDate=2026-06-16");

    expect(screen.queryByDisplayValue("2026-06-16")).toBeNull();
  });

  it("does nothing for what is archived", () => {
    show("", true);

    expect(box("startDate")).toBeDisabled();
    expect(box("startTimeInDay")).toBeDisabled();
  });

  it("goes back to the time plan it was opened from", () => {
    show(
      "&timePlanReason=for-time-plan&timePlanRefId=9&timePlanActivityRefId=12&sourceStartDate=2026-06-16",
    );

    expect(
      screen.getByRole("link", { name: "Close" }).getAttribute("href"),
    ).toMatch(/^\/app\/workspace\/apps\/time-plans\/9(\?|$)/u);
  });

  it("goes back to the calendar it was opened from, without the slot", () => {
    show(
      "&date=2026-06-15&sourceStartDate=2026-06-16&sourceStartTimeInDay=09:30",
    );

    const back = screen
      .getByRole("link", { name: "Close" })
      .getAttribute("href")!;
    expect(back).toMatch(/^\/app\/workspace\/calendar\?/u);
    expect(back).toContain("date=2026-06-15");
    expect(back).not.toContain("source");
  });
});
