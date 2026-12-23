import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { LocationDedupedBanner } from "#/core/common/sub/locations/component/location-deduped-banner";
import { renderWithProviders } from "#/core/testing/render";

describe("LocationDedupedBanner", () => {
  it("says a location nearby was used instead of a new one", async () => {
    renderWithProviders(<LocationDedupedBanner />);

    expect((await screen.findByRole("alert")).textContent).toContain(
      "used instead of creating a duplicate",
    );
  });
});
