import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";

import { PeriodTag } from "#/core/common/component/period-tag";
import { renderWithProviders } from "#/core/testing/render";

describe("PeriodTag", () => {
  it("names the value, in a colour of its own", async () => {
    renderWithProviders(
      <>
        <PeriodTag period={RecurringTaskPeriod.DAILY} />
        <PeriodTag period={RecurringTaskPeriod.YEARLY} />
      </>,
    );

    expect(
      (await screen.findByText("Daily")).closest(".MuiChip-root")!.className,
    ).toContain("MuiChip-colorInfo");
    expect(
      (await screen.findByText("Yearly")).closest(".MuiChip-root")!.className,
    ).toContain("MuiChip-colorError");
  });
});
