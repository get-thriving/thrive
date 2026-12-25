import {
  AccessLevel,
  AccessStatusReason,
  type EntityId,
  NamedEntityTag,
} from "@jupiter/webapi-client";
import { screen, within } from "@testing-library/react";
import type { ComponentProps } from "react";
import { describe, expect, it, vi } from "vitest";

import { AccessPanel } from "#/core/common/sub/access/components/access-panel";
import {
  accessRoutes,
  ADA,
  anAccessStatus,
  BOB,
  CAROL,
} from "#/core/common/sub/access/testing/access-routes";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";
import { renderWithProviders } from "#/core/testing/render";

function show(
  props: Partial<ComponentProps<typeof AccessPanel>> = {},
  server = accessRoutes(),
) {
  const rendered = renderWithProviders(
    <AccessPanel
      entityType={NamedEntityTag.DOC}
      entityRefId={"3" as EntityId}
      topLevelInfo={makeTopLevelInfo()}
      inputsEnabled
      returnLocation="/app/workspace/apps/docs/no-parent/3"
      owner={ADA}
      accessStatus={anAccessStatus(ADA.ref_id, AccessLevel.OWNER)}
      {...props}
    />,
    {
      path: "/app/workspace/apps/docs/no-parent/3",
      routes: [
        ...server.routes,
        {
          path: "/app/workspace/apps/docs",
          Component: () => <p>All the docs</p>,
        },
      ],
    },
  );
  return { ...rendered, server };
}

async function waitForTheDialogToClose() {
  await vi.waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
}

async function waitUntil(done: () => boolean) {
  await vi.waitFor(() => expect(done()).toBe(true));
}

describe("AccessPanel", () => {
  it("lets the owner invite others, at a level of their choosing", async () => {
    const { user, server } = show();

    expect(await screen.findByText("Ada (ada@example.com)")).toBeTruthy();
    await screen.findByText("Bob (bob@example.com)");
    await user.click(screen.getByRole("button", { name: "Invite" }));
    const dialog = await screen.findByRole("dialog");
    const invite = within(dialog).getByRole("button", { name: "Invite" });
    expect(invite).toBeDisabled();
    await user.type(
      within(dialog).getByRole("combobox", { name: "Search by name or email" }),
      "da",
    );
    await user.click(
      await screen.findByRole("option", { name: "Dan (dan@example.com)" }),
    );
    await user.click(within(dialog).getByRole("button", { name: "Writer" }));
    await user.click(invite);

    await waitForTheDialogToClose();
    // The router loads the search again after the invite is saved.
    expect(new Set(server.searches)).toEqual(new Set(["da"]));
    expect(server.sent.invite).toEqual([
      expect.objectContaining({
        accessLevel: AccessLevel.WRITER,
        entityType: "Doc",
        entityRefId: "3",
        userRefIds: "4",
      }),
    ]);
    // The list is loaded again, to show who was invited.
    expect(server.loads.length).toBeGreaterThanOrEqual(2);
  });

  it("keeps the invite open with what went wrong", async () => {
    const { user } = show({}, accessRoutes({ fail: true }));

    await screen.findByText("Bob (bob@example.com)");
    await user.click(screen.getByRole("button", { name: "Invite" }));
    const dialog = await screen.findByRole("dialog");
    await user.type(
      within(dialog).getByRole("combobox", { name: "Search by name or email" }),
      "da",
    );
    await user.click(
      await screen.findByRole("option", { name: "Dan (dan@example.com)" }),
    );
    await user.click(within(dialog).getByRole("button", { name: "Invite" }));

    expect(await within(dialog).findByText("Could not invite")).toBeTruthy();
    await user.click(within(dialog).getByRole("button", { name: "Cancel" }));
    await waitForTheDialogToClose();
  });

  it("lets the owner change or take back a grant", async () => {
    const { user, server } = show();

    await user.click(await screen.findByRole("button", { name: "Reader" }));
    await screen.findByText("Bob (bob@example.com)");
    // The grant's buttons are off until its change is saved.
    await waitUntil(() => server.sent.update.length === 1);
    await waitUntil(
      () =>
        !screen.getByRole<HTMLButtonElement>("button", {
          name: "Remove access",
        }).disabled,
    );
    await user.click(screen.getByRole("button", { name: "Remove access" }));
    await waitUntil(() => server.sent.remove.length === 1);

    expect(server.sent.update).toEqual([
      {
        entityType: "Doc",
        entityRefId: "3",
        accessGrantRefId: "62",
        accessLevel: AccessLevel.READER,
      },
    ]);
    expect(server.sent.remove).toEqual([
      { entityType: "Doc", entityRefId: "3", accessGrantRefId: "62" },
    ]);
  });

  it("says when a grant could not be taken back", async () => {
    const { user } = show({}, accessRoutes({ fail: true }));

    await user.click(
      await screen.findByRole("button", { name: "Remove access" }),
    );

    expect(await screen.findByText("Could not remove")).toBeTruthy();
  });

  it("lets one with a grant of their own forget the entity", async () => {
    const { user, server } = show({
      accessStatus: anAccessStatus(BOB.ref_id, AccessLevel.WRITER),
      forgetReturnLocation: "/app/workspace/apps/docs",
    });

    expect(screen.queryByRole("button", { name: "Invite" })).toBeNull();
    await user.click(await screen.findByRole("button", { name: "Forget" }));
    await user.click(await screen.findByRole("button", { name: "Yes" }));

    expect(await screen.findByText("All the docs")).toBeTruthy();
    expect(server.sent.forget).toEqual([
      {
        entityType: "Doc",
        entityRefId: "3",
        accessGrantRefId: "62",
        returnLocation: "/app/workspace/apps/docs",
      },
    ]);
  });

  it("offers nothing to one who only inherits access", async () => {
    show({
      accessStatus: anAccessStatus(
        CAROL.ref_id,
        AccessLevel.READER,
        AccessStatusReason.INHERITED,
      ),
    });

    await screen.findByText("Bob (bob@example.com)");
    expect(screen.queryByRole("button", { name: "Invite" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Forget" })).toBeNull();
  });
});
