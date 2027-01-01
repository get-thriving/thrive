import { screen } from "@testing-library/react";
import { expect, it } from "vitest";

import {
  InitiativeTimelineBar,
  InitiativeTimelineScale,
} from "#/core/apps/initiatives/component/timeline";
import { TODAY } from "#/core/apps/initiatives/testing/initiative";
import { initiativeTimeline } from "#/core/apps/initiatives/timeline";
import { renderWithProviders } from "#/core/testing/render";

it("names the quarters, and today", async () => {
  renderWithProviders(
    <InitiativeTimelineScale
      timeline={initiativeTimeline([], TODAY, 8)}
      today={TODAY}
    />,
  );

  expect(await screen.findByText("2026 Q2")).toBeTruthy();
  expect(screen.getByText("2027")).toBeTruthy();
  expect(screen.getByText("today")).toBeTruthy();
});

it("is a bar from where it starts, with a tick at today", async () => {
  const { container } = renderWithProviders(
    <InitiativeTimelineBar left={0.25} width={0.5} now={0.4} color="red" />,
  );

  await expect
    .poll(() => container.querySelectorAll("[aria-hidden] > div").length)
    .toBe(2);
  const [bar, tick] = container.querySelectorAll("[aria-hidden] > div");
  expect(getComputedStyle(bar)).toMatchObject({ left: "25%", width: "50%" });
  expect(getComputedStyle(tick).left).toBe("40%");
});
