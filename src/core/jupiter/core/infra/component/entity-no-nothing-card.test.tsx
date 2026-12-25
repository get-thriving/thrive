import { DocsHelpSubject } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { EntityNoNothingCard } from "#/core/infra/component/entity-no-nothing-card";
import { renderWithProviders } from "#/core/testing/render";

describe("EntityNoNothingCard", () => {
  it("offers to add the first one, keeping the filters of the page", async () => {
    renderWithProviders(
      <EntityNoNothingCard
        title="No habits"
        message="There are no habits yet."
        newEntityLocations="/app/workspace/habits/new"
        helpSubject={DocsHelpSubject.HABITS}
      />,
      { path: "/app/workspace/habits" },
    );

    expect(await screen.findByText("There are no habits yet.")).toBeTruthy();
    expect(
      screen.getByRole("link", { name: "Add New" }).getAttribute("href"),
    ).toBe("/app/workspace/habits/new");
  });

  it("adds the first one with an action of the page", async () => {
    renderWithProviders(
      <EntityNoNothingCard
        title="No journal"
        message="Nothing written."
        newEntityAction="create"
        helpSubject={DocsHelpSubject.JOURNALS}
      />,
    );

    const button = await screen.findByRole("button", { name: "Add New" });
    expect(button.getAttribute("name")).toBe("intent");
    expect(button.getAttribute("value")).toBe("create");
    expect(screen.queryByRole("link", { name: "Add New" })).toBeNull();
  });
});
