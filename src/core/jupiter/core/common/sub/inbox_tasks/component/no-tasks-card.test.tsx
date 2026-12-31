import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { InboxTasksNoTasksCard } from "#/core/common/sub/inbox_tasks/component/no-tasks-card";
import { renderWithProviders } from "#/core/testing/render";

describe("InboxTasksNoTasksCard", () => {
  it("says there is nothing to show", () => {
    renderWithProviders(<InboxTasksNoTasksCard parent="chore" />);

    expect(screen.getByText("You have to start somewhere")).toBeInTheDocument();
    expect(
      screen.getByText(/There are no inbox tasks to show/),
    ).toBeInTheDocument();
  });

  it("offers no way to create a parent without a place to create it", () => {
    renderWithProviders(
      <InboxTasksNoTasksCard parent="chore" parentLabel="New Chore" />,
    );

    expect(screen.queryByRole("link")).not.toBeInTheDocument();
  });

  it("links to creating a parent when it has a place to do it", () => {
    renderWithProviders(
      <InboxTasksNoTasksCard
        parent="chore"
        parentLabel="New Chore"
        parentNewLocations="/app/workspace/chores/new"
      />,
    );

    expect(screen.getByText(/or create a new chore/)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "New Chore" })).toHaveAttribute(
      "href",
      "/app/workspace/chores/new",
    );
  });
});
