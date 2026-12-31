import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { Location } from "@jupiter/webapi-client";

import {
  formatLocationNames,
  LocationTag,
} from "#/core/common/sub/locations/component/location-tag";
import { renderWithProviders } from "#/core/testing/render";

describe("LocationTag", () => {
  it("names a place, a key one marked as home", async () => {
    renderWithProviders(
      <>
        <LocationTag location={{ name: "Home", is_key: true } as Location} />
        <LocationTag location={{ name: "Gym", is_key: false } as Location} />
      </>,
    );

    expect(await screen.findByTestId("HomeIcon")).toBeTruthy();
    expect(screen.getByTestId("LocationOnIcon")).toBeTruthy();
    expect(screen.getByText("Gym")).toBeTruthy();
  });
});

describe("formatLocationNames", () => {
  it("lists the names of the places", () => {
    expect(
      formatLocationNames([
        { name: "Home" } as Location,
        { name: "Gym" } as Location,
      ]),
    ).toBe("Home · Gym");
  });
});
