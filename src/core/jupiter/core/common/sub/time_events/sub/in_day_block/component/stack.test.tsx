import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { TimeEventInDayBlockStack } from "#/core/common/sub/time_events/sub/in_day_block/component/stack";
import { anInDayEntry } from "#/core/common/sub/time_events/testing/in-day-entry";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";
import { renderWithProviders } from "#/core/testing/render";

describe("TimeEventInDayBlockStack", () => {
  it("is a section of the events in a day, counted, with a way to add one", async () => {
    renderWithProviders(
      <TimeEventInDayBlockStack
        topLevelInfo={makeTopLevelInfo()}
        inputsEnabled
        title="Time blocks"
        createLocation="/app/workspace/calendar/new"
        entries={[anInDayEntry()]}
      />,
    );

    expect(await screen.findByText("Time blocks")).toBeTruthy();
    expect(screen.getByText("1 event")).toBeTruthy();
    expect(screen.getByRole("link", { name: "Add" }).getAttribute("href")).toBe(
      "/app/workspace/calendar/new",
    );
  });

  it("has no way to add one where none is given", async () => {
    renderWithProviders(
      <TimeEventInDayBlockStack
        topLevelInfo={makeTopLevelInfo()}
        inputsEnabled
        title="Time blocks"
        entries={[]}
      />,
    );

    expect(await screen.findByText("Time blocks")).toBeTruthy();
    expect(screen.queryByRole("link", { name: "Add" })).toBeNull();
  });
});
