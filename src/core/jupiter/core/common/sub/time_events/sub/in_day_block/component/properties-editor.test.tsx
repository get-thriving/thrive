import type { Timezone } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { useSearchParams } from "react-router";
import { describe, expect, it } from "vitest";

import { TimeEventInDayBlockPropertiesEditor } from "#/core/common/sub/time_events/sub/in_day_block/component/properties-editor";
import { anInDayBlock } from "#/core/common/sub/time_events/testing/in-day-entry";
import { aFieldError } from "#/core/infra/action-result";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";
import { renderWithProviders } from "#/core/testing/render";

function input(name: string): HTMLInputElement {
  return document.querySelector<HTMLInputElement>(`input[name='${name}']`)!;
}

function Query() {
  const [query] = useSearchParams();
  return <p>query {query.toString()}</p>;
}

describe("TimeEventInDayBlockPropertiesEditor", () => {
  it("shows when the block is, in the time zone of the user", async () => {
    renderWithProviders(
      <>
        <Query />
        <TimeEventInDayBlockPropertiesEditor
          title="Properties"
          name="Stand-up"
          inDayBlock={anInDayBlock({
            start_date: "2026-06-15" as never,
            start_time_in_day: "23:30" as never,
            buffer_before_mins: 5,
          })}
          timezone={"Europe/Bucharest" as Timezone}
          inputsEnabled
          topLevelInfo={makeTopLevelInfo()}
          actionData={aFieldError("/start_date", "Too far")}
        />
      </>,
    );

    expect(await screen.findByText("Properties")).toBeTruthy();
    expect(input("name").value).toBe("Stand-up");
    // 23:30 UTC is 02:30 the next day in Bucharest in the summer.
    expect(input("startDate").value).toBe("2026-06-16");
    expect(input("startTimeInDay").value).toBe("02:30");
    expect(input("durationMins").value).toBe("45");
    expect(input("bufferBeforeMins").value).toBe("5");
    expect(input("bufferAfterMins").value).toBe("");
    expect(input("timeEventRefId").value).toBe("21");
    expect(input("userTimezone").value).toBe("Europe/Bucharest");
    expect(screen.getByText("Too far")).toBeTruthy();
    expect(
      screen.getByText(
        "query sourceStartDate=2026-06-16&sourceStartTimeInDay=02%3A30&sourceDurationMins=45",
      ),
    ).toBeTruthy();
    expect(screen.getByRole("button", { name: "Save" })).toBeTruthy();
    expect(screen.getByRole("button", { name: "Remove Event" })).toBeTruthy();
  });

  it("changes the time and the length as they are picked", async () => {
    const { user } = renderWithProviders(
      <TimeEventInDayBlockPropertiesEditor
        title="Properties"
        name="Stand-up"
        inDayBlock={anInDayBlock()}
        timezone={"UTC" as Timezone}
        inputsEnabled
        topLevelInfo={makeTopLevelInfo()}
      />,
    );

    await user.click(await screen.findByRole("button", { name: "60m" }));
    expect(input("durationMins").value).toBe("60");
    await user.click(screen.getAllByRole("button", { name: "15m" })[1]);
    expect(input("bufferBeforeMins").value).toBe("15");
  });

  it("turns the fields off, the start time among them, when inputs are off", async () => {
    renderWithProviders(
      <TimeEventInDayBlockPropertiesEditor
        title="Properties"
        name="Stand-up"
        inDayBlock={anInDayBlock()}
        timezone={"UTC" as Timezone}
        inputsEnabled={false}
        topLevelInfo={makeTopLevelInfo()}
      />,
    );

    await screen.findByText("Properties");
    expect(screen.getByLabelText("Start Date")).toBeDisabled();
    expect(screen.getByLabelText("Start Time")).toBeDisabled();
  });
});
