import type { EntityId, UserLight } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import {
  UserLightChip,
  formatUserLightLabel,
} from "#/core/users/components/user-light-chip";
import { renderWithProviders } from "#/core/testing/render";

const BOB = {
  ref_id: "2" as EntityId,
  name: "Bob",
  email_address: "bob@example.com",
} as UserLight;

describe("UserLightChip", () => {
  it("says whom a shared entity is from", () => {
    renderWithProviders(
      <UserLightChip user={BOB} currentUserRefId={"1" as EntityId} />,
    );

    const chip = screen.getByText("From @Bob");
    expect(chip.closest("[title]")!.getAttribute("title")).toBe(
      "Bob (bob@example.com)",
    );
  });

  it("says nothing of one's own", () => {
    const { container } = renderWithProviders(
      <UserLightChip user={BOB} currentUserRefId={"2" as EntityId} />,
    );

    expect(container.textContent).toBe("");
  });
});

describe("formatUserLightLabel", () => {
  it("gives the name and the email address", () => {
    expect(formatUserLightLabel(BOB)).toBe("Bob (bob@example.com)");
  });
});
