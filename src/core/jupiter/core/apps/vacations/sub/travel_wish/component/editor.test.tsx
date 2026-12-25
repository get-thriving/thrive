import type { Contact, Tag } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { TravelWishEditor } from "#/core/apps/vacations/sub/travel_wish/component/editor";
import { aTravelWish } from "#/core/apps/vacations/testing/vacation";
import { HOME } from "#/core/common/sub/locations/testing/location-routes";
import { aFieldError } from "#/core/infra/action-result";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

const HEALTH = { ref_id: "9", name: "Health" } as Tag;
const GRACE = { ref_id: "5", name: "Grace" } as Contact;

function input(name: string): HTMLInputElement {
  return document.querySelector<HTMLInputElement>(`input[name='${name}']`)!;
}

function show(inputsEnabled: boolean) {
  return renderWithProviders(
    <TravelWishEditor
      travelWish={aTravelWish("4")}
      tags={[HEALTH]}
      contacts={[GRACE]}
      locations={[HOME]}
      allTags={[HEALTH]}
      allContacts={[GRACE]}
      inputsEnabled={inputsEnabled}
      topLevelInfo={makeTopLevelInfo()}
      actionResult={aFieldError("/name", "Too long")}
    />,
  );
}

describe("TravelWishEditor", () => {
  it("edits a wish, and makes a vacation of it", async () => {
    show(true);

    expect(await screen.findByText("Too long")).toBeTruthy();
    expect(input("name").value).toBe("See Lisbon");
    expect(input("tags").value).toBe("Health");
    expect(input("contacts_names").value).toBe("Grace");
    expect(input("locations").value).toBe("1");
    expect(screen.getByRole("button", { name: "Save" })).toBeEnabled();
    expect(
      screen
        .getByRole("link", { name: /Create vacation/u })
        .getAttribute("href"),
    ).toBe(
      "/app/workspace/apps/vacations/vacation/new-from-wish?travelWishId=4",
    );
  });

  it("changes nothing when inputs are off", async () => {
    show(false);

    await screen.findByText("Properties");
    expect(input("name")).toBeDisabled();
    expect(screen.getByRole("button", { name: "Save" })).toBeDisabled();
  });
});
