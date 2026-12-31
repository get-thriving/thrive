import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { Contact } from "@jupiter/webapi-client";

import { ContactTag } from "#/core/common/sub/contacts/component/contact-tag";
import { renderWithProviders } from "#/core/testing/render";

describe("ContactTag", () => {
  it("names the contact, as it is mentioned", async () => {
    renderWithProviders(<ContactTag contact={{ name: "Ada" } as Contact} />);

    expect(await screen.findByText("@Ada")).toBeTruthy();
  });
});
