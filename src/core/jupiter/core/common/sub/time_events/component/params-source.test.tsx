import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { ADate, TimeInDay } from "@jupiter/webapi-client";
import { useState } from "react";
import { useSearchParams } from "react-router";

import { TimeEventParamsSource } from "#/core/common/sub/time_events/component/params-source";
import { renderWithProviders } from "#/core/testing/render";

function Page() {
  const [shown, setShown] = useState(true);
  const [searchParams] = useSearchParams();
  return (
    <>
      <p>query {searchParams.toString() || "none"}</p>
      <button onClick={() => setShown(false)}>leave</button>
      {shown && (
        <TimeEventParamsSource
          startDate={"2026-06-15" as ADate}
          startTimeInDay={"09:30" as TimeInDay}
          durationMins={45}
        />
      )}
    </>
  );
}

describe("TimeEventParamsSource", () => {
  it("puts the time it is for in the address, and takes it out after", async () => {
    const { user } = renderWithProviders(<Page />);

    expect(
      await screen.findByText(
        "query sourceStartDate=2026-06-15&sourceStartTimeInDay=09%3A30&sourceDurationMins=45",
      ),
    ).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "leave" }));
    expect(await screen.findByText("query none")).toBeTruthy();
  });
});
