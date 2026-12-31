import type { Location } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { LocationsFilterPicker } from "#/core/common/sub/locations/component/locations-filter-picker";
import {
  HOME,
  locationRoutes,
} from "#/core/common/sub/locations/testing/location-routes";
import { renderWithProviders } from "#/core/testing/render";

describe("LocationsFilterPicker", () => {
  it("finds places that exist, and adds the one picked to the filter", async () => {
    const server = locationRoutes();
    const onChange = vi.fn();
    const { user } = renderWithProviders(
      <LocationsFilterPicker
        value={[HOME]}
        onChange={onChange}
        inputsEnabled
      />,
      { routes: server.routes },
    );

    const field = await screen.findByRole("combobox", { name: "Locations" });
    await user.click(field);
    expect(screen.getByText("Selected")).toBeTruthy();
    await user.type(field, "gy");
    const gym = await screen.findByRole("option", { name: "Gym" });
    // Only places that exist: nothing off the map.
    expect(screen.queryByRole("option", { name: /Central Park/u })).toBeNull();
    await user.click(gym);
    expect(onChange).toHaveBeenCalledWith([
      HOME,
      expect.objectContaining({ ref_id: "2" }) as Location,
    ]);
  });

  it("says what to do before anything is typed", async () => {
    const { user } = renderWithProviders(
      <LocationsFilterPicker value={[]} onChange={vi.fn()} inputsEnabled />,
    );

    await user.click(
      await screen.findByRole("combobox", { name: "Locations" }),
    );
    expect(screen.getByText("Type to search locations")).toBeTruthy();
  });
});
