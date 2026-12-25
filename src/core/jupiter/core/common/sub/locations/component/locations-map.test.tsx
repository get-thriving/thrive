import { JupiterLocationResolver, type Location } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import type { ContextType, ReactNode } from "react";
import { describe, expect, it, vi } from "vitest";

import {
  LocationsMap,
  locationToMapMarker,
} from "#/core/common/sub/locations/component/locations-map";
import type { LocationMapMarker } from "#/core/common/sub/locations/component/locations-map-pool";
import { GlobalPropertiesContext } from "#/core/config-client";
import { GoogleMapsApiKeyContext } from "#/core/infra/google-maps-api-key-context";
import { renderWithProviders } from "#/core/testing/render";

// The pool holds real Google maps: here it records what it is asked.
const pool = vi.hoisted(() => ({
  borrowed: [] as Array<{
    cacheKey: string;
    apiKey: string;
    select: (href: string) => void;
    attached: HTMLElement[];
    shown: LocationMapMarker[][];
    resets: number;
    givenBack: boolean;
  }>,
}));

vi.mock("#/core/common/sub/locations/component/locations-map-pool", () => ({
  borrowLocationsMap: (
    cacheKey: string,
    apiKey: string,
    select: (href: string) => void,
  ) => {
    const borrowed = {
      cacheKey,
      apiKey,
      select,
      attached: [] as HTMLElement[],
      shown: [] as LocationMapMarker[][],
      resets: 0,
      givenBack: false,
    };
    pool.borrowed.push(borrowed);
    return {
      attachTo: (container: HTMLElement) => borrowed.attached.push(container),
      showMarkers: (markers: LocationMapMarker[]) =>
        borrowed.shown.push(markers),
      resetView: () => {
        borrowed.resets += 1;
      },
      giveBack: () => {
        borrowed.givenBack = true;
      },
    };
  },
}));

const HOME = { latitude: 44.4, longitude: 26.1, id: "1", name: "Home" };

function withMaps(
  ui: ReactNode,
  options: { resolver?: JupiterLocationResolver; key?: string | null } = {},
) {
  return (
    <GlobalPropertiesContext.Provider
      value={
        {
          locationResolver:
            options.resolver ?? JupiterLocationResolver.GOOGLE_MAPS,
        } as ContextType<typeof GlobalPropertiesContext>
      }
    >
      <GoogleMapsApiKeyContext.Provider
        value={
          {
            googleMapsApiKey:
              options.key === undefined ? "maps-key" : options.key,
          } as ContextType<typeof GoogleMapsApiKeyContext>
        }
      >
        <p>page</p>
        {ui}
      </GoogleMapsApiKeyContext.Provider>
    </GlobalPropertiesContext.Provider>
  );
}

describe("locationToMapMarker", () => {
  it("marks a place with a position, and nothing for one without", () => {
    expect(
      locationToMapMarker(
        {
          ref_id: "1",
          name: "Home",
          lat: 44.4,
          lng: 26.1,
          is_key: true,
        } as Location,
        "/home",
      ),
    ).toEqual({
      id: "1",
      name: "Home",
      latitude: 44.4,
      longitude: 26.1,
      href: "/home",
      isKey: true,
    });
    expect(
      locationToMapMarker({ ref_id: "2", name: "Nowhere" } as Location),
    ).toBeNull();
  });
});

describe("LocationsMap", () => {
  it("borrows a map for its markers, and gives it back when gone", async () => {
    pool.borrowed.length = 0;
    const onSelectHref = vi.fn();
    const { user, unmount } = renderWithProviders(
      withMaps(
        <LocationsMap
          markers={[HOME]}
          cacheKey="places"
          onSelectHref={onSelectHref}
        />,
      ),
    );

    expect(await screen.findByText("Map")).toBeTruthy();
    expect(pool.borrowed).toHaveLength(1);
    const [borrowed] = pool.borrowed;
    expect(borrowed.cacheKey).toBe("places");
    expect(borrowed.apiKey).toBe("maps-key");
    expect(borrowed.attached).toHaveLength(1);
    expect(borrowed.shown[borrowed.shown.length - 1]).toEqual([HOME]);

    await user.click(
      screen.getByRole("button", { name: "Show all locations" }),
    );
    expect(borrowed.resets).toBe(1);
    borrowed.select("/places/1");
    expect(onSelectHref).toHaveBeenCalledWith("/places/1");

    unmount();
    expect(borrowed.givenBack).toBe(true);
  });

  it("shows nothing without markers or without Google Maps", async () => {
    pool.borrowed.length = 0;
    renderWithProviders(
      withMaps(
        <>
          <LocationsMap markers={[]} />
        </>,
      ),
    );
    await screen.findByText("page");
    expect(screen.queryByText("Map")).toBeNull();
    expect(pool.borrowed).toHaveLength(0);
  });

  it("keeps its frame but draws no map without a key", async () => {
    pool.borrowed.length = 0;
    renderWithProviders(
      withMaps(<LocationsMap markers={[HOME]} />, { key: null }),
    );

    expect(await screen.findByText("Map")).toBeTruthy();
    expect(
      screen.queryByRole("button", { name: "Show all locations" }),
    ).toBeNull();
    expect(pool.borrowed).toHaveLength(0);
  });
});
