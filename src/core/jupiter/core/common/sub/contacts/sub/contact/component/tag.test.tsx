import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { Contact } from "@jupiter/webapi-client";

import { ContactTag } from "#/core/common/sub/contacts/sub/contact/component/tag";
import { renderWithProviders } from "#/core/testing/render";

describe("ContactTag", () => {
  it("names the contact", async () => {
    renderWithProviders(<ContactTag contact={{ name: "Bob" } as Contact} />);

    expect(await screen.findByText("Bob")).toBeTruthy();
  });
});
