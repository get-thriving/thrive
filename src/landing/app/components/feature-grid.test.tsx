import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { FeatureGrid } from "~/components/feature-grid";
import { FEATURE_GROUPS } from "~/components/feature-groups";

describe("the feature grid", () => {
  it("shows every feature of every group", () => {
    render(<FeatureGrid />);

    for (const group of FEATURE_GROUPS) {
      expect(screen.getByText(group.label)).toBeInTheDocument();
      for (const feature of group.features) {
        expect(
          screen.getByRole("heading", { name: feature.name }),
        ).toBeInTheDocument();
        expect(screen.getByText(feature.description)).toBeInTheDocument();
      }
    }
  });

  it("is where the features link goes", () => {
    render(<FeatureGrid />);

    expect(document.getElementById("features")).not.toBeNull();
  });
});
