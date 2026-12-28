import type { Contact, Tag } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { SmartListItemEditor } from "#/core/apps/smart_lists/sub/item/component/editor";
import { aSmartListItem } from "#/core/apps/smart_lists/testing/smart-list-item";
import { HOME } from "#/core/common/sub/locations/testing/location-routes";
import { renderWithProviders } from "#/core/testing/render";
import { recordPosts } from "#/core/testing/route-page";

const PATH = "/app/workspace/apps/smart-lists/2/6";

const HEALTH = { ref_id: "9", name: "Health" } as Tag;
const GRACE = { ref_id: "5", name: "Grace" } as Contact;

function input(name: string): HTMLInputElement {
  return document.querySelector<HTMLInputElement>(`input[name='${name}']`)!;
}

function show(inputsEnabled: boolean) {
  const posts = recordPosts();
  const rendered = renderWithProviders(
    <SmartListItemEditor
      action={PATH}
      item={aSmartListItem("6")}
      genericTags={[HEALTH]}
      contacts={[GRACE]}
      location={HOME}
      allTags={[HEALTH]}
      allContacts={[GRACE]}
      inputsEnabled={inputsEnabled}
    />,
    { path: PATH, action: posts.action },
  );
  return { ...rendered, posts };
}

describe("SmartListItemEditor", () => {
  it("edits an item, whether it is done, and its link, a row at a time", async () => {
    const { user, posts } = show(true);

    expect(await screen.findByRole("textbox", { name: "Name" })).toHaveValue(
      "Read Middlemarch",
    );
    expect(input("url").value).toBe("https://books.example/middlemarch");
    expect(input("generic_tags_names").value).toBe("Health");
    expect(input("contacts_names").value).toBe("Grace");
    const done = screen.getByRole("switch", { name: "Is Done" });
    expect(done).not.toBeChecked();
    await user.click(done);
    expect(done).toBeChecked();
    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "is-done", isDone: "true" });
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();

    const url = screen.getByRole("textbox", { name: "Url [Optional]" });
    await user.clear(url);
    await user.type(url, "https://books.example/m{Enter}");
    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "url", url: "https://books.example/m" });
  });

  it("changes nothing when inputs are off", async () => {
    show(false);

    await screen.findByText("Properties");
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
    // Disabled, so they don't look as if they could be typed in.
    expect(screen.getByRole("textbox", { name: "Name" })).toBeDisabled();
    expect(
      screen.getByRole("textbox", { name: "Url [Optional]" }),
    ).toBeDisabled();
    expect(screen.getByRole("switch", { name: "Is Done" })).toBeDisabled();
  });
});
