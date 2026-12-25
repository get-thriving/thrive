import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { EntityAccessRow } from "#/core/common/sub/access/components/entity-access-row";
import { renderWithProviders } from "#/core/testing/render";

describe("EntityAccessRow", () => {
  it("says who, with their access and where it comes from", async () => {
    renderWithProviders(
      <EntityAccessRow
        label="user"
        userLabel="Bob (bob@example.com)"
        accessLevelControl={<button>Writer</button>}
        sourceNote={<span>through the project</span>}
      />,
    );

    expect(await screen.findByText("user:")).toBeTruthy();
    expect(screen.getByText("access:")).toBeTruthy();
    expect(screen.getByRole("button", { name: "Writer" })).toBeTruthy();
    expect(screen.getByText("through the project")).toBeTruthy();
  });

  it("says only who, for the owner", async () => {
    renderWithProviders(
      <EntityAccessRow label="owner" userLabel="Ada (ada@example.com)" />,
    );

    expect(await screen.findByText("owner:")).toBeTruthy();
    expect(screen.queryByText("access:")).toBeNull();
  });
});
