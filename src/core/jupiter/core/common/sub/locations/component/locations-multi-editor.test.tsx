import { screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { LocationsMultiEditor } from "#/core/common/sub/locations/component/locations-multi-editor";
import {
  HOME,
  locationRoutes,
} from "#/core/common/sub/locations/testing/location-routes";
import { renderWithProviders } from "#/core/testing/render";

describe("LocationsMultiEditor", () => {
  it("shows the places linked, and adds the ones picked", async () => {
    const server = locationRoutes();
    const { user } = renderWithProviders(
      <LocationsMultiEditor
        name="locations"
        linkedLocations={[HOME]}
        defaultValue={["1"]}
        inputsEnabled
        owner="Habit:std:3"
      />,
      { routes: server.routes },
    );

    const field = await screen.findByRole("combobox", { name: "Locations" });
    await user.click(field);
    const linked = screen.getByText("Linked").closest("li")!;
    expect(within(linked).getByRole("option", { name: /Home/u })).toBeTruthy();

    await user.type(field, "gy");
    await user.click(await screen.findByRole("option", { name: "Gym" }));
    await waitFor(() =>
      expect(server.saves).toEqual([
        { owner: "Habit:std:3", locations: "1,2" },
      ]),
    );
    expect(field).toHaveValue("");
  });
});
