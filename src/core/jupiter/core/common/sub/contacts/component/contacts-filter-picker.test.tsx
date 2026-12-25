import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { Contact, EntityId } from "@jupiter/webapi-client";

import { ContactsFilterPicker } from "#/core/common/sub/contacts/component/contacts-filter-picker";
import { renderWithProviders } from "#/core/testing/render";

const CONTACTS = [
  { ref_id: "1", name: "Ada" },
  { ref_id: "2", name: "Bob" },
] as Contact[];

describe("ContactsFilterPicker", () => {
  it("shows the contacts chosen by name, and gives back the ids picked", async () => {
    const onChange = vi.fn();
    const { user } = renderWithProviders(
      <ContactsFilterPicker
        allContacts={CONTACTS}
        value={["2" as EntityId]}
        onChange={onChange}
        inputsEnabled
        label="People"
      />,
    );

    expect(await screen.findByText("Bob")).toBeTruthy();
    await user.click(screen.getByRole("combobox", { name: "People" }));
    await user.click(screen.getByRole("option", { name: "Ada" }));
    expect(onChange).toHaveBeenCalledWith(["2", "1"]);
  });
});
