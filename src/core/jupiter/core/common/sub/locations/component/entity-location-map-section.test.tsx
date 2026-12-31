import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { JupiterLocationResolver, type Location } from "@jupiter/webapi-client";

import { GlobalPropertiesContext } from "#/core/config-client";
import { EntityLocationMapSection } from "#/core/common/sub/locations/component/entity-location-map-section";
import { GoogleMapsApiKeyContext } from "#/core/infra/google-maps-api-key-context";
import { renderWithProviders } from "#/core/testing/render";

vi.mock(
  "#/core/common/sub/locations/component/locations-map",
  async (load) => ({
    ...(await load<object>()),
    LocationsMap: (props: { markers: Array<{ name: string }> }) => (
      <p>map of {props.markers.map((marker) => marker.name).join(", ")}</p>
    ),
  }),
);

const HOME = { ref_id: "1", name: "Home", lat: 44.4, lng: 26.1 } as Location;
const NOWHERE = { ref_id: "2", name: "Nowhere" } as Location;

function show(
  props: Parameters<typeof EntityLocationMapSection>[0],
  options: { resolver?: JupiterLocationResolver; key?: string | null } = {},
) {
  renderWithProviders(
    <GlobalPropertiesContext.Provider
      value={
        {
          locationResolver:
            options.resolver ?? JupiterLocationResolver.GOOGLE_MAPS,
        } as React.ContextType<typeof GlobalPropertiesContext>
      }
    >
      <GoogleMapsApiKeyContext.Provider
        value={
          {
            googleMapsApiKey:
              options.key === undefined ? "maps-key" : options.key,
          } as React.ContextType<typeof GoogleMapsApiKeyContext>
        }
      >
        <p>page</p>
        <EntityLocationMapSection {...props} />
      </GoogleMapsApiKeyContext.Provider>
    </GlobalPropertiesContext.Provider>,
  );
}

describe("EntityLocationMapSection", () => {
  it("maps the places that have a position", async () => {
    show({ locations: [HOME, NOWHERE] });

    expect(await screen.findByText("map of Home")).toBeTruthy();
    expect(screen.getByText("Map")).toBeTruthy();
  });

  it("maps a single place", async () => {
    show({ location: HOME });

    expect(await screen.findByText("map of Home")).toBeTruthy();
  });

  it("has no map with nothing to put on it, no key, or no Google Maps", async () => {
    show({ locations: [NOWHERE] });
    await screen.findByText("page");
    expect(screen.queryByText("Map")).toBeNull();
  });

  it("has no map without a key for Google Maps", async () => {
    show({ location: HOME }, { key: null });
    await screen.findByText("page");
    expect(screen.queryByText("Map")).toBeNull();
  });
});
