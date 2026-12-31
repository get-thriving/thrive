import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { LocationSearchNameField } from "#/core/common/sub/locations/component/location-search-name-field";
import { locationRoutes } from "#/core/common/sub/locations/testing/location-routes";
import { renderWithProviders } from "#/core/testing/render";

describe("LocationSearchNameField", () => {
  it("suggests places off the map, and fills in the one picked", async () => {
    const server = locationRoutes();
    const onCandidateSelected = vi.fn();
    const { user } = renderWithProviders(
      <LocationSearchNameField
        defaultValue=""
        inputsEnabled
        onCandidateSelected={onCandidateSelected}
      />,
      { routes: server.routes },
    );

    const field = await screen.findByRole("combobox", { name: "Name" });
    await user.click(field);
    await user.type(field, "park");
    await user.click(
      await screen.findByRole("option", { name: /Central Park/u }),
    );

    expect(onCandidateSelected).toHaveBeenCalledWith({
      name: "Central Park",
      addressLine: "5th Ave",
      country: "",
      latitude: "",
      longitude: "",
    });
    expect(field).toHaveValue("Central Park");
  });

  it("keeps a name typed in, and goes back to the first one when the form is reset", async () => {
    const { user } = renderWithProviders(
      <form>
        <LocationSearchNameField
          defaultValue="Home"
          inputsEnabled
          onCandidateSelected={vi.fn()}
        />
        <button type="reset">Reset</button>
      </form>,
    );

    const field = await screen.findByRole("combobox", { name: "Name" });
    await user.clear(field);
    await user.type(field, "Cabin");
    expect(field).toHaveValue("Cabin");
    await user.click(screen.getByRole("button", { name: "Reset" }));
    expect(field).toHaveValue("Home");
  });
});
