import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { EntityId } from "@jupiter/webapi-client";

import { ChosenEntitiesList } from "#/core/common/component/chosen-entities-list";
import { renderWithProviders } from "#/core/testing/render";

const ENTITIES = [
  { refId: "1" as EntityId, name: "Walk" },
  { refId: "2" as EntityId, name: "Read", tag: <span>key</span> },
];

describe("ChosenEntitiesList", () => {
  it("says so when nothing is chosen", async () => {
    renderWithProviders(
      <ChosenEntitiesList
        entities={[]}
        onRemove={vi.fn()}
        inputsEnabled
        emptyMessage="Nothing picked yet"
      />,
    );

    expect(await screen.findByText("Nothing picked yet")).toBeTruthy();
  });

  it("numbers an ordered list, and moves and removes its entities", async () => {
    const onMove = vi.fn();
    const onRemove = vi.fn();
    const { user } = renderWithProviders(
      <ChosenEntitiesList
        entities={ENTITIES}
        onMove={onMove}
        onRemove={onRemove}
        inputsEnabled
        emptyMessage="Nothing picked yet"
      />,
    );

    expect(await screen.findByText("2.")).toBeTruthy();
    expect(screen.getByText("key")).toBeTruthy();
    expect(screen.getByRole("button", { name: "Move Walk up" })).toBeDisabled();
    expect(
      screen.getByRole("button", { name: "Move Read down" }),
    ).toBeDisabled();
    await user.click(screen.getByRole("button", { name: "Move Walk down" }));
    expect(onMove).toHaveBeenCalledWith(0, 1);
    await user.click(screen.getByRole("button", { name: "Move Read up" }));
    expect(onMove).toHaveBeenCalledWith(1, -1);
    await user.click(screen.getByRole("button", { name: "Remove Read" }));
    expect(onRemove).toHaveBeenCalledWith("2");
  });

  it("is a plain set without a way to move, and frozen while inputs are off", async () => {
    renderWithProviders(
      <ChosenEntitiesList
        entities={ENTITIES}
        onRemove={vi.fn()}
        inputsEnabled={false}
        emptyMessage="Nothing picked yet"
      />,
    );

    expect(
      await screen.findByRole("button", { name: "Remove Walk" }),
    ).toBeDisabled();
    expect(screen.queryByText("1.")).toBeNull();
    expect(screen.queryByRole("button", { name: "Move Walk down" })).toBeNull();
  });
});
