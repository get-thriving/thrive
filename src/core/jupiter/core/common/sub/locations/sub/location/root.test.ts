import type { Location } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  locationGps,
  sortLocationsNaturally,
} from "#/core/common/sub/locations/sub/location/root";

function location(name: string, extra: Partial<Location> = {}): Location {
  return { name, is_key: false, ...extra } as Location;
}

describe("locations", () => {
  it("sorts key locations first, then by name", () => {
    const locations = [
      location("Office"),
      location("Home", { is_key: true }),
      location("Gym"),
      location("Cabin", { is_key: true }),
    ];

    expect(sortLocationsNaturally(locations).map((it) => it.name)).toEqual([
      "Cabin",
      "Home",
      "Gym",
      "Office",
    ]);
    expect(locations[0].name).toBe("Office");
  });

  it("gives the coordinates of a location that has both", () => {
    expect(locationGps(location("Home", { lat: 44.4, lng: 26.1 }))).toEqual({
      latitude: 44.4,
      longitude: 26.1,
    });
    expect(locationGps(location("Home", { lat: 0, lng: 0 }))).toEqual({
      latitude: 0,
      longitude: 0,
    });
    expect(locationGps(location("Home", { lat: 44.4 }))).toBeNull();
    expect(locationGps(location("Home", { lat: null, lng: 26.1 }))).toBeNull();
  });
});
