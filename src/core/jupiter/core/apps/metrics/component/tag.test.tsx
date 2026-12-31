import type { Metric } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { MetricTag } from "#/core/apps/metrics/component/tag";
import { renderWithProviders } from "#/core/testing/render";

describe("MetricTag", () => {
  it("names the metric", async () => {
    renderWithProviders(<MetricTag metric={{ name: "Weight" } as Metric} />);

    const chip = (await screen.findByText("Weight")).closest(".MuiChip-root")!;
    expect(chip.className).toContain("MuiChip-colorPrimary");
  });
});
