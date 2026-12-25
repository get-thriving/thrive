import type { Contact, Tag } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { SmartListItemEditor } from "#/core/apps/smart_lists/sub/item/component/editor";
import { aSmartListItem } from "#/core/apps/smart_lists/testing/smart-list-item";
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
    <SmartListItemEditor
      item={aSmartListItem("6")}
      genericTags={[HEALTH]}
      contacts={[GRACE]}
      location={HOME}
      allTags={[HEALTH]}
      allContacts={[GRACE]}
      inputsEnabled={inputsEnabled}
      topLevelInfo={makeTopLevelInfo()}
      actionResult={aFieldError("/url", "Not a link")}
    />,
  );
}

describe("SmartListItemEditor", () => {
  it("edits an item, whether it is done, and its link", async () => {
    const { user } = show(true);

    expect(await screen.findByText("Not a link")).toBeTruthy();
    expect(screen.getByLabelText("Name")).toHaveValue("Read Middlemarch");
    expect(input("url").value).toBe("https://books.example/middlemarch");
    expect(input("generic_tags_names").value).toBe("Health");
    expect(input("contacts_names").value).toBe("Grace");
    const done = screen.getByRole("switch", { name: "Is Done" });
    expect(done).not.toBeChecked();
    await user.click(done);
    expect(done).toBeChecked();
    expect(screen.getByRole("button", { name: "Save" })).toBeEnabled();
  });

  it("offers no save, and changes nothing, when inputs are off", async () => {
    show(false);

    await screen.findByText("Properties");
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
    // Disabled, so they don't look as if they could be typed in.
    expect(screen.getByLabelText("Name")).toBeDisabled();
    expect(screen.getByLabelText("Url [Optional]")).toBeDisabled();
    expect(screen.getByRole("switch", { name: "Is Done" })).toBeDisabled();
  });
});
