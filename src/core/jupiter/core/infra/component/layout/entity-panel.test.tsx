import { type EntityId, NamedEntityTag } from "@jupiter/webapi-client";
import { screen, waitFor } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import { renderWithProviders } from "#/core/testing/render";

describe("EntityPanel", () => {
  it("is a list named by the app it is in, with its count, and no close", async () => {
    renderWithProviders(
      <EntityPanel kind="trunk" returnLocation="/app/workspace" count={4}>
        <p>the habits</p>
      </EntityPanel>,
      { path: "/app/workspace/apps/habits" },
    );

    expect(await screen.findByText("the habits")).toBeTruthy();
    expect(screen.getByRole("button", { name: "Habits" })).toBeTruthy();
    expect(document.querySelector("[data-strata-count]")!.textContent).toBe(
      "4",
    );
    expect(screen.queryByRole("link", { name: "Close" })).toBeNull();
    expect(document.getElementById("trunk-panel-form")).toBeNull();
  });

  it("is an entity named by its kind and id, which closes to where it came from", async () => {
    renderWithProviders(
      <EntityPanel
        kind="leaf"
        fakeKey="/app/workspace/habits/3"
        inputsEnabled
        entityType={NamedEntityTag.HABIT}
        entityRefId={"3" as EntityId}
        returnLocation="/app/workspace/habits"
        actions={<button type="button">Save</button>}
      >
        <p>the habit</p>
      </EntityPanel>,
      { path: "/app/workspace/habits/3" },
    );

    expect(await screen.findByText("the habit")).toBeTruthy();
    expect(screen.getByRole("button", { name: "Habit #3" })).toBeTruthy();
    expect(
      screen.getByRole("link", { name: /Close/u }).getAttribute("href"),
    ).toBe("/app/workspace/habits");
    expect(document.getElementById("leaf-panel-form")).toContainElement(
      screen.getByRole("button", { name: "Save" }),
    );
  });

  it("asks before archiving the entity", async () => {
    const { user } = renderWithProviders(
      <EntityPanel
        kind="leaf"
        fakeKey="/app/workspace/habits/3"
        inputsEnabled
        title="Walk"
        entityType={NamedEntityTag.HABIT}
        entityRefId={"3" as EntityId}
        showArchiveButton
        returnLocation="/app/workspace/habits"
      >
        <p>the habit</p>
      </EntityPanel>,
      { path: "/app/workspace/habits/3" },
    );

    expect(await screen.findByRole("button", { name: "Walk" })).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "Menu" }));
    await user.click(screen.getByRole("menuitem", { name: /Archive…/u }));
    expect(await screen.findByRole("dialog")).toBeTruthy();
  });

  it("has no header of its own when disabled", async () => {
    renderWithProviders(
      <EntityPanel
        kind="leaflet"
        fakeKey="/app/workspace/habits/3/side"
        inputsEnabled
        disabled
      >
        <p>the side</p>
      </EntityPanel>,
      { path: "/app/workspace/habits/3/side" },
    );

    expect(await screen.findByText("the side")).toBeTruthy();
    expect(document.getElementById("leaf-panel-form")).toBeNull();
    expect(document.getElementById("leaflet-panel")).not.toBeNull();
  });

  it("puts the keyboard in the name of what it makes", async () => {
    renderWithProviders(
      <EntityPanel
        kind="leaf"
        fakeKey="/app/workspace/habits/new"
        inputsEnabled
        returnLocation="/app/workspace/habits"
      >
        <input name="name" aria-label="Name" />
      </EntityPanel>,
      { path: "/app/workspace/habits/new" },
    );

    const name = await screen.findByLabelText("Name");
    await waitFor(() => expect(document.activeElement).toBe(name));
    expect(name.getAttribute("autocomplete")).toBe("off");
  });

  it("leaves the keyboard to what is made inside of the entity it has", async () => {
    renderWithProviders(
      <EntityPanel
        kind="leaf"
        fakeKey="/app/workspace/habits/3"
        inputsEnabled
        entityType={NamedEntityTag.HABIT}
        entityRefId={"3" as EntityId}
        returnLocation="/app/workspace/habits"
      >
        <input name="name" aria-label="Name" />
        <input aria-label="Of what is made" />
      </EntityPanel>,
      { path: "/app/workspace/habits/3/parts/new" },
    );

    const made = await screen.findByLabelText("Of what is made");
    made.focus();
    // The panel would take it within a frame or two.
    await new Promise((resolve) => setTimeout(resolve, 100));
    expect(made).toHaveFocus();
    expect(screen.getByLabelText("Name")).not.toHaveAttribute("autocomplete");
  });
});
