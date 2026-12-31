import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { EntityPageLink } from "#/core/infra/component/entity-page-link";
import { ActionSingle } from "#/core/infra/component/section-actions";
import { renderWithProviders } from "#/core/testing/render";

describe("EntityPageLink", () => {
  it("opens the entity's own page, after the section's other actions", async () => {
    renderWithProviders(
      <EntityPageLink
        id="target-habit"
        text="Habit"
        link="/app/workspace/apps/habits/habits/3"
        actions={[ActionSingle({ text: "Gen", value: "target-habit-gen" })]}
      />,
    );

    expect(await screen.findByRole("button", { name: "Gen" })).toBeEnabled();
    expect(
      document.querySelector("a[href='/app/workspace/apps/habits/habits/3']"),
    ).not.toBeNull();
  });

  it("turns the actions off with the inputs, but not the link", async () => {
    renderWithProviders(
      <EntityPageLink
        id="target-habit"
        text="Habit"
        link="/app/workspace/apps/habits/habits/3"
        actions={[ActionSingle({ text: "Gen", value: "target-habit-gen" })]}
        inputsEnabled={false}
      />,
    );

    expect(await screen.findByRole("button", { name: "Gen" })).toBeDisabled();
    expect(
      document.querySelector("a[href='/app/workspace/apps/habits/habits/3']"),
    ).not.toBeNull();
  });
});
