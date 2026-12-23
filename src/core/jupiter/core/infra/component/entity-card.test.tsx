import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import {
  EntityCard,
  EntityFakeLink,
  EntityLink,
} from "#/core/infra/component/entity-card";
import { renderWithProviders } from "#/core/testing/render";

describe("EntityCard", () => {
  it("is an item of a list, which can be marked done or not done", async () => {
    const onMarkDone = vi.fn();
    const onMarkNotDone = vi.fn();
    const { user } = renderWithProviders(
      <EntityCard
        entityId="habit-3"
        allowMarkDone
        allowMarkNotDone
        onMarkDone={onMarkDone}
        onMarkNotDone={onMarkNotDone}
        extraControls={<button>More</button>}
      >
        Walk
      </EntityCard>,
    );

    const card = (await screen.findByText("Walk")).closest("#habit-3")!;
    expect(card).toHaveAttribute("data-strata-item", "");
    expect(card).not.toHaveAttribute("data-strata-selectable");
    expect(screen.getByRole("button", { name: "More" })).toBeTruthy();

    await user.click(screen.getByRole("button", { name: "Mark done" }));
    expect(onMarkDone).toHaveBeenCalledOnce();
    await user.click(screen.getByRole("button", { name: "Mark not done" }));
    expect(onMarkNotDone).toHaveBeenCalledOnce();
  });

  it("offers no marks it does not allow", async () => {
    renderWithProviders(<EntityCard>Walk</EntityCard>);

    await screen.findByText("Walk");
    expect(screen.queryByRole("button")).toBeNull();
  });

  it("is picked, not opened, where it can be selected", async () => {
    const onClick = vi.fn();
    const { user } = renderWithProviders(
      <EntityCard entityId="habit-3" allowSelect selected onClick={onClick}>
        Walk
      </EntityCard>,
    );

    const card = (await screen.findByText("Walk")).closest("#habit-3")!;
    expect(card).toHaveAttribute("data-strata-selectable", "");
    await user.click(card);
    expect(onClick).toHaveBeenCalledOnce();
  });
});

describe("EntityLink", () => {
  it("leads to the entity, keeping the filters of the list", async () => {
    renderWithProviders(
      <EntityLink to="/app/workspace/habits/3">Walk</EntityLink>,
      { path: "/app/workspace/habits" },
    );

    expect(
      (await screen.findByRole("link", { name: "Walk" })).getAttribute("href"),
    ).toBe("/app/workspace/habits/3");
  });

  it("is a link that leads nowhere as a block", async () => {
    renderWithProviders(
      <>
        <EntityLink to="/app/workspace/habits/3" block>
          Walk
        </EntityLink>
        <EntityFakeLink inline light singleLine>
          Run
        </EntityFakeLink>
      </>,
    );

    expect((await screen.findByText("Walk")).tagName).toBe("SPAN");
    expect(screen.getByText("Run").tagName).toBe("SPAN");
    expect(screen.queryByRole("link")).toBeNull();
  });
});
