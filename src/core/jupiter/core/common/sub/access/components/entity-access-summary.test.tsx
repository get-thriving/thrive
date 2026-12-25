import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { UserLight } from "@jupiter/webapi-client";

import { EntityAccessSummary } from "#/core/common/sub/access/components/entity-access-summary";
import { renderWithProviders } from "#/core/testing/render";

describe("EntityAccessSummary", () => {
  it("names the owner of the entity", async () => {
    renderWithProviders(
      <EntityAccessSummary
        owner={{ name: "Ada", email_address: "ada@example.com" } as UserLight}
      />,
    );

    expect(await screen.findByText("owner:")).toBeTruthy();
    expect(screen.getByText("Ada (ada@example.com)")).toBeTruthy();
  });
});
