import { screen, act } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { GoogleMapsApiKeyContext } from "@jupiter/core/infra/google-maps-api-key-context";
import { GlobalPropertiesContext } from "@jupiter/core/config-client";
import { JupiterLocationResolver, type Location } from "@jupiter/webapi-client";
import type { ContextType, ReactNode } from "react";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import { itExplainsLoadErrors } from "@jupiter/core/testing/route-page";

import * as page from "~/routes/app/workspace/core/locations";

// The pool holds real Google maps: here it hands back what a marker picked
// on the map goes to.
const pool = vi.hoisted(() => ({
  select: undefined as undefined | ((href: string) => void),
}));

vi.mock(
  "@jupiter/core/common/sub/locations/component/locations-map-pool",
  () => ({
    borrowLocationsMap: (
      _cacheKey: string,
      _apiKey: string,
      select: (href: string) => void,
    ) => {
      pool.select = select;
      return {
        attachTo: () => undefined,
        showMarkers: () => undefined,
        resetView: () => undefined,
        giveBack: () => undefined,
      };
    },
  }),
);

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

describe("the locations list", () => {
  it("loads the locations that are not archived", async () => {
    apiClient.locations.locationFind.mockResolvedValue({
      locations: [{ ref_id: "1" }],
    } as never);

    expect(
      await page.loader(loaderArgs("/app/workspace/core/locations")),
    ).toEqual({
      locations: [{ ref_id: "1" }],
    });
    expect(apiClient.locations.locationFind).toHaveBeenCalledWith({
      allow_archived: false,
    });
  });
});

function WithMaps(props: { children: ReactNode }) {
  return (
    <GlobalPropertiesContext.Provider
      value={
        {
          locationResolver: JupiterLocationResolver.GOOGLE_MAPS,
        } as ContextType<typeof GlobalPropertiesContext>
      }
    >
      <GoogleMapsApiKeyContext.Provider
        value={
          { googleMapsApiKey: "maps-key" } as ContextType<
            typeof GoogleMapsApiKeyContext
          >
        }
      >
        {props.children}
      </GoogleMapsApiKeyContext.Provider>
    </GlobalPropertiesContext.Provider>
  );
}

describe("the locations list, shown", () => {
  const LOCATIONS = [
    { ref_id: "1", name: "Gym", is_key: false } as Location,
    {
      ref_id: "2",
      name: "Home",
      is_key: true,
      address_line: "1 Main St",
      country: "RO",
      lat: 44.4,
      lng: 26.1,
    } as Location,
    { ref_id: "3", name: "Cafe", is_key: false } as Location,
  ];

  function showLocations(locations: Location[]) {
    return renderRoute(page, {
      path: "/app/workspace/core/locations",
      loaderData: { locations },
      wrapper: WithMaps,
      routes: [
        {
          path: "/app/workspace/core/locations/:id",
          Component: () => <p>Opened</p>,
        },
      ],
    });
  }

  it("lists the key ones first, then by name, with what is known of each", async () => {
    showLocations(LOCATIONS);

    const links = await screen.findAllByRole("link", {
      name: /(Home|Cafe|Gym)/u,
    });
    expect(links.map((link) => link.getAttribute("href"))).toEqual([
      "/app/workspace/core/locations/2",
      "/app/workspace/core/locations/3",
      "/app/workspace/core/locations/1",
    ]);
    expect(screen.getByText("1 Main St")).toBeTruthy();
    expect(screen.getByText("RO")).toBeTruthy();
  });

  it("opens the location picked on the map", async () => {
    showLocations(LOCATIONS);

    await screen.findAllByRole("link", { name: /Home/u });
    await expect.poll(() => pool.select).toBeDefined();
    act(() => pool.select!("/app/workspace/core/locations/2"));

    expect(await screen.findByText("Opened")).toBeTruthy();
  });

  it("says when there are none", async () => {
    showLocations([]);

    expect(await screen.findByText("No Locations")).toBeTruthy();
  });

  itExplainsLoadErrors(page, {
    path: "/app/workspace/core/locations",
    error: "There was an error loading the locations! Please try again!",
  });
});
