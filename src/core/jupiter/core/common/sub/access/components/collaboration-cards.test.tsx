import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { ADate } from "@jupiter/webapi-client";

import {
  CollaborationInviteCard,
  CollaborationRequestCard,
} from "#/core/common/sub/access/components/collaboration-cards";
import {
  anInvite,
  aRequest,
} from "#/core/common/sub/access/testing/collaboration";
import { renderWithProviders } from "#/core/testing/render";

const TODAY = "2026-06-15" as ADate;

describe("CollaborationInviteCard", () => {
  it("says who invited you to what, and takes or turns down the invite", async () => {
    const onAcknowledge = vi.fn();
    const onCancel = vi.fn();
    const { user } = renderWithProviders(
      <CollaborationInviteCard
        entry={anInvite()}
        today={TODAY}
        invitePath="/invites/40"
        onAcknowledge={onAcknowledge}
        onCancel={onCancel}
      />,
    );

    const link = await screen.findByRole("link", {
      name: /User Bob \(bob@example.com\) invited you with writer access to Habit Walk/u,
    });
    expect(link.getAttribute("href")).toBe("/invites/40");
    await user.click(screen.getByRole("button", { name: "Mark done" }));
    expect(onAcknowledge).toHaveBeenCalled();
    await user.click(screen.getByRole("button", { name: "Mark not done" }));
    expect(onCancel).toHaveBeenCalled();
  });

  it("cannot be decided on without both answers, or with inputs off", async () => {
    renderWithProviders(
      <>
        <CollaborationInviteCard
          entry={anInvite()}
          today={TODAY}
          invitePath="/invites/40"
          onAcknowledge={vi.fn()}
        />
        <CollaborationInviteCard
          entry={anInvite("41")}
          today={TODAY}
          invitePath="/invites/41"
          inputsEnabled={false}
          onAcknowledge={vi.fn()}
          onCancel={vi.fn()}
        />
      </>,
    );

    expect(await screen.findAllByRole("link")).toHaveLength(2);
    expect(screen.queryByRole("button", { name: "Mark done" })).toBeNull();
  });
});

describe("CollaborationRequestCard", () => {
  it("says who asks you for access, and grants or refuses it", async () => {
    const onAccept = vi.fn();
    const onReject = vi.fn();
    const { user } = renderWithProviders(
      <CollaborationRequestCard
        entry={aRequest()}
        today={TODAY}
        subjectMode="from"
        requestPath="/requests/50"
        onAccept={onAccept}
        onReject={onReject}
      />,
    );

    expect(
      await screen.findByRole("link", {
        name: /User Bob \(bob@example.com\) is asking for reader access to Habit Walk/u,
      }),
    ).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "Mark done" }));
    expect(onAccept).toHaveBeenCalled();
    await user.click(screen.getByRole("button", { name: "Mark not done" }));
    expect(onReject).toHaveBeenCalled();
  });

  it("says whom you asked, with nothing to decide", async () => {
    renderWithProviders(
      <CollaborationRequestCard
        entry={aRequest()}
        today={TODAY}
        subjectMode="to"
        requestPath="/requests/50"
        onAccept={vi.fn()}
        onReject={vi.fn()}
      />,
    );

    expect(
      await screen.findByRole("link", {
        name: /Asking user Bob \(bob@example.com\) for reader access to Habit Walk/u,
      }),
    ).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Mark done" })).toBeNull();
  });
});
