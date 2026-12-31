import { beforeEach, describe, expect, it, vi } from "vitest";

const loader = vi.hoisted(() => ({
  setOptions: vi.fn(),
  importLibrary: vi.fn(async (library: string) => ({ library })),
}));
vi.mock("@googlemaps/js-api-loader", () => loader);

import {
  loadGoogleMapsLibrary,
  resolvedPlaceFromGooglePlace,
} from "#/core/common/sub/locations/component/google-maps-loader";

describe("loadGoogleMapsLibrary", () => {
  beforeEach(() => {
    loader.setOptions.mockClear();
  });

  it("sets the key once and loads each library asked for", async () => {
    expect(await loadGoogleMapsLibrary("key-1", "maps")).toEqual({
      library: "maps",
    });
    expect(await loadGoogleMapsLibrary("key-1", "marker")).toEqual({
      library: "marker",
    });

    expect(loader.setOptions).toHaveBeenCalledTimes(1);
    expect(loader.setOptions).toHaveBeenCalledWith({
      key: "key-1",
      v: "weekly",
    });
  });
});

describe("resolvedPlaceFromGooglePlace", () => {
  it("reads a place of the new Places API", () => {
    expect(
      resolvedPlaceFromGooglePlace({
        id: "place-1",
        displayName: { text: " Cismigiu Gardens " },
        formattedAddress: "Bulevardul Regina Elisabeta, Bucharest",
        location: { lat: () => 44.43, lng: () => 26.09 },
        addressComponents: [
          { types: ["locality"], shortText: "Bucharest" },
          { types: ["country", "political"], shortText: "ro" },
        ],
      }),
    ).toEqual({
      name: "Cismigiu Gardens",
      addressLine: "Bulevardul Regina Elisabeta, Bucharest",
      country: "RO",
      latitude: 44.43,
      longitude: 26.09,
      sourceId: "place-1",
    });
  });

  it("reads a place of the old Places API", () => {
    expect(
      resolvedPlaceFromGooglePlace({
        place_id: "old-1",
        name: "Old Town",
        formatted_address: "Somewhere",
        geometry: { location: { lat: 1.5, lng: 2.5 } },
        address_components: [{ types: ["country"], short_name: "fr" }],
      }),
    ).toEqual({
      name: "Old Town",
      addressLine: "Somewhere",
      country: "FR",
      latitude: 1.5,
      longitude: 2.5,
      sourceId: "old-1",
    });
  });

  it("names a place with no name by its address", () => {
    expect(
      resolvedPlaceFromGooglePlace({
        displayName: { text: "  " },
        formattedAddress: "1 Main Street",
      }),
    ).toEqual({
      name: "1 Main Street",
      addressLine: "1 Main Street",
      country: null,
      latitude: null,
      longitude: null,
      sourceId: null,
    });
  });

  it("leaves out what is missing or not of the right kind", () => {
    expect(
      resolvedPlaceFromGooglePlace({
        name: "Bare",
        location: { lat: (() => "north") as unknown as () => number },
        addressComponents: [{ types: ["country"], shortText: " " }],
      }),
    ).toMatchObject({ country: null, latitude: null, longitude: null });
  });

  it("gives nothing for a place with no name and no address", () => {
    expect(resolvedPlaceFromGooglePlace({ id: "x" })).toBeNull();
    expect(resolvedPlaceFromGooglePlace({ displayName: null })).toBeNull();
  });
});
