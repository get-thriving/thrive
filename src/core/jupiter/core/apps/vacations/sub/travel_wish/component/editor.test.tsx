import type { Contact, Tag } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { TravelWishEditor } from "#/core/apps/vacations/sub/travel_wish/component/editor";
import { aTravelWish } from "#/core/apps/vacations/testing/vacation";
import { HOME } from "#/core/common/sub/locations/testing/location-routes";
import { renderWithProviders } from "#/core/testing/render";
import { recordPosts } from "#/core/testing/route-page";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

const PATH = "/app/workspace/apps/vacations/wish-list/4";

const HEALTH = { ref_id: "9", name: "Health" } as Tag;
const GRACE = { ref_id: "5", name: "Grace" } as Contact;

function input(name: string): HTMLInputElement {
  return document.querySelector<HTMLInputElement>(`input[name='${name}']`)!;
}

function show(inputsEnabled: boolean) {
  const posts = recordPosts();
  const rendered = renderWithProviders(
    <TravelWishEditor
      action={PATH}
      travelWish={aTravelWish("4")}
      tags={[HEALTH]}
      contacts={[GRACE]}
      locations={[HOME]}
      allTags={[HEALTH]}
      allContacts={[GRACE]}
      inputsEnabled={inputsEnabled}
      topLevelInfo={makeTopLevelInfo()}
    />,
    { path: PATH, action: posts.action },
  );
  return { ...rendered, posts };
}

describe("TravelWishEditor", () => {
  it("edits a wish, and makes a vacation of it", async () => {
    show(true);

    expect(await screen.findByRole("textbox", { name: "Name" })).toHaveValue(
      "See Lisbon",
    );
    expect(input("tags").value).toBe("Health");
    expect(input("contacts_names").value).toBe("Grace");
    expect(input("locations").value).toBe("1");
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
    expect(
      screen
        .getByRole("link", { name: /Create vacation/u })
        .getAttribute("href"),
    ).toBe(
      "/app/workspace/apps/vacations/vacation/new-from-wish?travelWishId=4",
    );
  });

  it("saves the name as its row", async () => {
    const { user, posts } = show(true);

    const name = await screen.findByRole("textbox", { name: "Name" });
    await user.clear(name);
    await user.type(name, "See Porto{Enter}");

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "name", name: "See Porto" });
  });

  it("changes nothing when inputs are off", async () => {
    show(false);

    expect(await screen.findByRole("textbox", { name: "Name" })).toBeDisabled();
  });
});
