import type { Contact } from "@jupiter/webapi-client";
import { act, screen, waitFor } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ContactsEditor } from "#/core/common/sub/contacts/component/contacts-editor";
import { renderWithProviders } from "#/core/testing/render";

const ALL = [
  { ref_id: "1", name: "Ada" },
  { ref_id: "2", name: "Bob" },
] as Contact[];

// The upsert route, which holds each save until the test lets it go.
function saveRoute() {
  const saves: string[] = [];
  const pending: Array<() => void> = [];
  return {
    saves,
    release: () => act(() => pending.shift()!()),
    route: {
      path: "/app/workspace/core/contacts/upsert-contacts",
      action: async ({ request }: { request: Request }) => {
        const form = await request.formData();
        expect(form.get("owner")).toBe("Habit:std:3");
        saves.push(form.get("contacts") as string);
        await new Promise<void>((resolve) => pending.push(resolve));
        return { theType: "no-error-no-data" };
      },
    },
  };
}

function sent(): string {
  return document.querySelector<HTMLInputElement>("input[name='contacts']")!
    .value;
}

describe("ContactsEditor", () => {
  it("saves each change, one at a time, and says saved only when the last is back", async () => {
    const server = saveRoute();
    const { user } = renderWithProviders(
      <ContactsEditor
        name="contacts"
        allContacts={ALL}
        defaultValue={["1"]}
        inputsEnabled
        owner="Habit:std:3"
      />,
      { routes: [server.route] },
    );

    expect(sent()).toBe("Ada");
    const field = await screen.findByRole("combobox", { name: "Contacts" });
    await user.click(field);
    await user.click(screen.getByRole("option", { name: "Bob" }));
    await waitFor(() => expect(server.saves).toEqual(["Ada,Bob"]));
    expect(screen.getByText("Saving...")).toBeTruthy();

    // A second change while the first is on its way waits for it.
    await user.type(field, "Fresh{Enter}");
    expect(sent()).toBe("Ada,Bob,Fresh");
    expect(server.saves).toHaveLength(1);

    server.release();
    await waitFor(() => expect(server.saves).toHaveLength(2));
    expect(server.saves[1]).toBe("Ada,Bob,Fresh");
    expect(screen.queryByText("Saved!")).toBeNull();

    server.release();
    expect(await screen.findByText("Saved!")).toBeTruthy();
    expect(screen.queryByText("Saving...")).toBeNull();
  });

  it("keeps the ones linked from elsewhere, and cannot change what another user owns", async () => {
    renderWithProviders(
      <ContactsEditor
        name="contacts"
        allContacts={[]}
        linkedContacts={ALL}
        defaultValue={["2"]}
        inputsEnabled
        entityOwnerRefId="9"
        owner="Habit:std:3"
      />,
    );

    expect(await screen.findByText("Bob")).toBeTruthy();
    expect(sent()).toBe("Bob");
    expect(screen.getByRole("combobox", { name: "Contacts" })).toHaveAttribute(
      "readonly",
    );
  });
});
