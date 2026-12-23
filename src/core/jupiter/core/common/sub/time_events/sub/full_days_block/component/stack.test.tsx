import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { TimeEventFullDaysBlockStack } from "#/core/common/sub/time_events/sub/full_days_block/component/stack";
import { aFullDaysEntry } from "#/core/common/sub/time_events/testing/full-days-entry";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";
import { renderWithProviders } from "#/core/testing/render";

describe("TimeEventFullDaysBlockStack", () => {
  it("is a section of the events of whole days, counted", async () => {
    renderWithProviders(
      <TimeEventFullDaysBlockStack
        topLevelInfo={makeTopLevelInfo()}
        inputsEnabled
        title="Whole days"
        entries={[aFullDaysEntry()]}
      />,
    );

    expect(await screen.findByText("Whole days")).toBeTruthy();
    expect(screen.getByText("1 event")).toBeTruthy();
    expect(screen.getByText("Summer in Crete")).toBeTruthy();
  });
});
