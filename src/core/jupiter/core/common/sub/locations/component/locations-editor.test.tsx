import { screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { LocationsEditor } from "#/core/common/sub/locations/component/locations-editor";
import {
  HOME,
  locationRoutes,
} from "#/core/common/sub/locations/testing/location-routes";
import { renderWithProviders } from "#/core/testing/render";

describe("LocationsEditor", () => {
  it("finds a place as it is typed, and links the one picked", async () => {
    const server = locationRoutes();
    const onSelectionChange = vi.fn();
    const { user } = renderWithProviders(
      <LocationsEditor
        name="location"
        linkedLocation={HOME}
        inputsEnabled
        owner="Habit:std:3"
        onSelectionChange={onSelectionChange}
      />,
      { routes: server.routes },
    );

    const field = await screen.findByRole("combobox", { name: "Location" });
    expect(field).toHaveValue("Home");
    expect(onSelectionChange).toHaveBeenLastCalledWith(["1"]);

    await user.clear(field);
    await user.type(field, "gy");
    const gym = await screen.findByRole("option", { name: "Gym" });
    expect(screen.getByText("Existing")).toBeTruthy();
    expect(screen.getByText("Suggested")).toBeTruthy();
    expect(screen.getByRole("option", { name: /Central Park/u })).toBeTruthy();
    await user.click(gym);

    expect(field).toHaveValue("Gym");
    expect(onSelectionChange).toHaveBeenLastCalledWith(["2"]);
    // Emptying the field took Home off, and that save is still on its way:
    // the Gym waits for it.
    await waitFor(() =>
      expect(server.saves).toEqual([{ owner: "Habit:std:3", locations: "" }]),
    );
    server.release();
    await waitFor(() => expect(server.saves).toHaveLength(2));
    expect(server.saves[1].locations).toBe("2");
  });

  it("says what to do before anything is typed", async () => {
    const { user } = renderWithProviders(
      <LocationsEditor name="location" inputsEnabled label="Where" />,
    );

    await user.click(await screen.findByRole("combobox", { name: "Where" }));
    expect(screen.getByText("Type to search locations")).toBeTruthy();
  });
});
