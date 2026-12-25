import { describe, expect, it } from "vitest";

import { MetricGraph } from "#/core/apps/metrics/component/metric-graph";
import { aMetricEntry } from "#/core/apps/metrics/testing/metric-entry";
import { renderWithProviders } from "#/core/testing/render";

describe("MetricGraph", () => {
  it("draws a box for the values of the metric", () => {
    const { container } = renderWithProviders(
      <MetricGraph sortedMetricEntries={[aMetricEntry("1")]} />,
    );

    expect(container.querySelector("div")).not.toBeNull();
  });

  it("draws nothing without entries", () => {
    const { container } = renderWithProviders(
      <MetricGraph sortedMetricEntries={[]} />,
    );

    expect(container.querySelector("div")).toBeNull();
  });
});
