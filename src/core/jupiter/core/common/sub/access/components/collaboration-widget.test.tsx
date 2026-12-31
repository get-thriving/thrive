import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { WidgetGeometry } from "@jupiter/webapi-client";
import { DateTime } from "luxon";

import { CollaborationWidget } from "#/core/common/sub/access/components/collaboration-widget";
import {
  anInvite,
  aRequest,
} from "#/core/common/sub/access/testing/collaboration";
import type { WidgetProps } from "#/core/home/component/common";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";
import { renderWithProviders } from "#/core/testing/render";

function props(
  collaboration?: Partial<NonNullable<WidgetProps["collaboration"]>>,
): WidgetProps {
  const topLevelInfo = makeTopLevelInfo();
  return {
    rightNow: DateTime.fromISO("2026-06-15T12:00:00Z"),
    timezone: topLevelInfo.user.timezone,
    topLevelInfo,
    geometry: {} as WidgetGeometry,
    collaboration:
      collaboration === undefined
        ? undefined
        : {
            invites: [],
            incomingRequests: [],
            outgoingRequests: [],
            inputsEnabled: true,
            onAcknowledgeInvite: vi.fn(),
            onCancelInvite: vi.fn(),
            onAcceptRequest: vi.fn(),
            onRejectRequest: vi.fn(),
            ...collaboration,
          },
  };
}

describe("CollaborationWidget", () => {
  it("says there is nothing, with no activity or none loaded", async () => {
    renderWithProviders(
      <>
        <CollaborationWidget {...props()} />
        <CollaborationWidget {...props({})} />
      </>,
    );

    expect(
      await screen.findAllByText("No Collaboration Activity"),
    ).toHaveLength(2);
  });

  it("groups the invites, the requests made of you and the ones you made", async () => {
    const onAcknowledgeInvite = vi.fn();
    const onRejectRequest = vi.fn();
    const { user } = renderWithProviders(
      <CollaborationWidget
        {...props({
          invites: [anInvite("40")],
          incomingRequests: [aRequest("50")],
          outgoingRequests: [aRequest("51")],
          onAcknowledgeInvite,
          onRejectRequest,
        })}
      />,
    );

    expect(await screen.findByText("Invites")).toBeTruthy();
    expect(screen.getByText("Asked of You")).toBeTruthy();
    expect(screen.getByText("Asking")).toBeTruthy();
    const hrefs = screen
      .getAllByRole("link")
      .map((link) => link.getAttribute("href"));
    expect(hrefs).toEqual([
      "/app/workspace/core/collaboration/invites/40",
      "/app/workspace/core/collaboration/requests/to-me/50",
      "/app/workspace/core/collaboration/requests/from-me/51",
    ]);

    const [acknowledge] = screen.getAllByRole("button", { name: "Mark done" });
    await user.click(acknowledge);
    expect(onAcknowledgeInvite).toHaveBeenCalledWith("40");
    const reject = screen.getAllByRole("button", { name: "Mark not done" })[1];
    await user.click(reject);
    expect(onRejectRequest).toHaveBeenCalledWith("50");
  });
});
