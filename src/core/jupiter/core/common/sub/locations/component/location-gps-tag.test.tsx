import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { GpsCoordinates } from "@jupiter/webapi-client";

import { LocationGpsTag } from "#/core/common/sub/locations/component/location-gps-tag";
import { renderWithProviders } from "#/core/testing/render";

describe("LocationGpsTag", () => {
  it("says where a place is, to three places, cut and not rounded", async () => {
    renderWithProviders(
      <LocationGpsTag
        gps={{ latitude: 44.43259, longitude: -26.10279 } as GpsCoordinates}
      />,
    );

    expect(await screen.findByText("44.432, -26.102")).toBeTruthy();
  });
});
