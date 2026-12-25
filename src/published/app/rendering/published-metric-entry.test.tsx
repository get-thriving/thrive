import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { aMetricEntry } from "@jupiter/core/apps/metrics/testing/metric-entry";
import { renderWithProviders } from "@jupiter/core/testing/render";

import { PublishedMetricEntryView } from "~/rendering/published-metric-entry";

describe("PublishedMetricEntryView", () => {
  it("shows the entry and its note, to read only", async () => {
    renderWithProviders(
      <PublishedMetricEntryView
        metricEntry={aMetricEntry("1")}
        tags={[]}
        contacts={[]}
        note={null}
      />,
    );

    const value = await screen.findByDisplayValue("72.5");
    expect(value).toBeDisabled();
    expect(screen.getByText("No note.")).toBeTruthy();
  });
});
