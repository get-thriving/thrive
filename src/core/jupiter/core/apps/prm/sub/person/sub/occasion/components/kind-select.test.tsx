import { OccasionKind } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { OccasionKindSelect } from "#/core/apps/prm/sub/person/sub/occasion/components/kind-select";
import { renderWithProviders } from "#/core/testing/render";

function value(): string {
  return document.querySelector<HTMLInputElement>("input[name='kind']")!.value;
}

describe("OccasionKindSelect", () => {
  it("picks the kind of occasion, and keeps it when picked again", async () => {
    const { user } = renderWithProviders(
      <OccasionKindSelect
        name="kind"
        defaultValue={OccasionKind.BIRTHDAY}
        inputsEnabled
      />,
    );

    expect(
      await screen.findByRole("button", { name: "Birthday" }),
    ).toHaveAttribute("aria-pressed", "true");
    for (const [label, kind] of [
      ["Anniversary", OccasionKind.ANNIVERSARY],
      ["Holiday", OccasionKind.HOLIDAY],
      ["Other", OccasionKind.OTHER],
      ["Other", OccasionKind.OTHER],
    ] as const) {
      await user.click(screen.getByRole("button", { name: label }));
      expect(value()).toBe(kind);
    }
  });

  it("is locked when inputs are off", async () => {
    renderWithProviders(
      <OccasionKindSelect
        name="kind"
        defaultValue={OccasionKind.HOLIDAY}
        inputsEnabled={false}
      />,
    );

    expect(
      await screen.findByRole("button", { name: "Birthday" }),
    ).toBeDisabled();
    expect(value()).toBe(OccasionKind.HOLIDAY);
  });

  it("tells of each kind picked", async () => {
    const changes: OccasionKind[] = [];
    const { user } = renderWithProviders(
      <OccasionKindSelect
        name="kind"
        defaultValue={OccasionKind.BIRTHDAY}
        inputsEnabled
        onChange={(kind) => changes.push(kind)}
      />,
    );

    await user.click(await screen.findByRole("button", { name: "Holiday" }));
    // Picked again, it stays picked: nothing changes.
    await user.click(screen.getByRole("button", { name: "Holiday" }));

    expect(changes).toEqual([OccasionKind.HOLIDAY]);
  });
});
