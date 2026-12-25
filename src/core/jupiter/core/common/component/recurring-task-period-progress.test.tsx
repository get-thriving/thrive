import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { ADate } from "@jupiter/webapi-client";

import { RecurringTaskPeriodProgress } from "#/core/common/component/recurring-task-period-progress";
import { renderWithProviders } from "#/core/testing/render";

describe("RecurringTaskPeriodProgress", () => {
  it("counts what was done of what was made, and says when the next is due", async () => {
    renderWithProviders(
      <RecurringTaskPeriodProgress
        generatedCount={4}
        doneCount={3}
        nextDueDate={"2026-06-20" as ADate}
      />,
    );

    expect(await screen.findByText("(3 done / 4 generated)")).toBeTruthy();
    expect(screen.getByText("Due 20/06/2026")).toBeTruthy();
  });
});
