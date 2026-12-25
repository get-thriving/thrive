import type { ComponentProps } from "react";
import {
  AccessLevel,
  type EntityId,
  NamedEntityTag,
} from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { EntityAccessList } from "#/core/common/sub/access/components/entity-access-list";
import {
  accessRoutes,
  ADA,
} from "#/core/common/sub/access/testing/access-routes";
import { renderWithProviders } from "#/core/testing/render";

function show(
  props: Partial<ComponentProps<typeof EntityAccessList>> = {},
  server = accessRoutes(),
) {
  const rendered = renderWithProviders(
    <EntityAccessList
      entityType={NamedEntityTag.DOC}
      entityRefId={"3" as EntityId}
      ownerRefId={ADA.ref_id as EntityId}
      {...props}
    />,
    { routes: server.routes },
  );
  return { ...rendered, server };
}

describe("EntityAccessList", () => {
  it("lists who else may see the entity, and how", async () => {
    const { server } = show();

    expect(await screen.findByText("Bob (bob@example.com)")).toBeTruthy();
    expect(server.loads).toEqual([{ entityType: "Doc", entityRefId: "3" }]);
    // The owner is not listed among the others.
    expect(screen.queryByText(/Ada/u)).toBeNull();
    expect(screen.getByRole("button", { name: "Writer" })).toHaveAttribute(
      "aria-pressed",
      "true",
    );
    // Carol's access comes from the folder, which is linked to.
    expect(screen.getByText("Carol (carol@example.com)")).toBeTruthy();
    expect(screen.getByText("Inherited")).toBeTruthy();
    expect(
      screen
        .getByRole("link", { name: 'Folder "Projects"' })
        .getAttribute("href"),
    ).toBe("/app/workspace/apps/docs/8");
    // Bob's level can be picked; Carol's is only told.
    expect(
      screen
        .getAllByText("Reader")
        .find((reader) => reader.closest(".MuiChip-root")),
    ).toBeTruthy();
    // Only Bob's own grant can be taken back, and only when that is allowed.
    const removes = screen.getAllByRole("button", { name: "Remove access" });
    expect(removes).toHaveLength(1);
    expect(removes[0]).toBeDisabled();
  });

  it("hands on a change of level or a removal of a grant of its own", async () => {
    const onUpdateGrant = vi.fn();
    const onRemoveGrant = vi.fn();
    const { user } = show({
      updateEnabled: true,
      onUpdateGrant,
      removeEnabled: true,
      onRemoveGrant,
    });

    await user.click(await screen.findByRole("button", { name: "Reader" }));
    expect(onUpdateGrant).toHaveBeenCalledWith("62", AccessLevel.READER);
    await user.click(screen.getByRole("button", { name: "Remove access" }));
    expect(onRemoveGrant).toHaveBeenCalledWith("62");
  });

  it("holds the controls while a change is on its way", async () => {
    show({
      updateEnabled: true,
      onUpdateGrant: vi.fn(),
      removeEnabled: true,
      onRemoveGrant: vi.fn(),
      updateInFlight: true,
      updatingGrantRefId: "62" as EntityId,
    });

    expect(
      await screen.findByRole("button", { name: "Writer" }),
    ).toBeDisabled();
    expect(
      screen.getByRole("button", { name: "Remove access" }),
    ).toBeDisabled();
  });

  it("says when no one else has access", async () => {
    show({}, accessRoutes({ entries: [] }));

    expect(await screen.findByText("No other users have access.")).toBeTruthy();
  });

  it("loads again when asked to", async () => {
    const server = accessRoutes();
    const { unmount } = show({ reloadKey: 0 }, server);
    await screen.findByText("Bob (bob@example.com)");
    unmount();
    show({ reloadKey: 1 }, server);
    await screen.findByText("Bob (bob@example.com)");

    expect(server.loads).toHaveLength(2);
  });
});
