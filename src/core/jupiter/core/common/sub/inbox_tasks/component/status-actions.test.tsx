import { screen } from "@testing-library/react";
import { InboxTaskStatus } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { renderWithProviders } from "#/core/testing/render";
import {
  InboxTaskStatusActions,
  inboxTaskStatusMoves,
} from "#/core/common/sub/inbox_tasks/component/status-actions";

function buttons() {
  return screen
    .getAllByRole("button")
    .map((button) => [button.textContent, button.getAttribute("value")]);
}

describe("InboxTaskStatusActions", () => {
  it.each([
    [
      InboxTaskStatus.NOT_STARTED,
      ["Mark Done", "Mark Not Done", "Start", "Block"],
    ],
    [
      InboxTaskStatus.IN_PROGRESS,
      ["Mark Done", "Mark Not Done", "Block", "Stop"],
    ],
    [
      InboxTaskStatus.BLOCKED,
      ["Mark Done", "Mark Not Done", "Restart", "Stop"],
    ],
    [InboxTaskStatus.DONE, ["Reactivate"]],
    [InboxTaskStatus.NOT_DONE, ["Reactivate"]],
  ])("moves a task that is %s on", (status, moves) => {
    renderWithProviders(
      <InboxTaskStatusActions
        status={status}
        inputsEnabled={true}
        canDelay={false}
      />,
    );

    expect(buttons().map(([text]) => text)).toEqual(moves);
  });

  it("leads with marking it done, while it is not done", () => {
    renderWithProviders(
      <InboxTaskStatusActions
        status={InboxTaskStatus.NOT_STARTED}
        inputsEnabled={true}
        canDelay={false}
      />,
    );

    expect(screen.getByRole("button", { name: "Mark Done" }).className).toMatch(
      /contained/u,
    );
    expect(screen.getByRole("button", { name: "Start" }).className).toMatch(
      /outlined/u,
    );
  });

  it("does not lead with reactivating it", () => {
    renderWithProviders(
      <InboxTaskStatusActions
        status={InboxTaskStatus.DONE}
        inputsEnabled={true}
        canDelay={false}
      />,
    );

    expect(
      screen.getByRole("button", { name: "Reactivate" }).className,
    ).toMatch(/outlined/u);
  });

  it("pushes back its dates when it may, under the form's prefix", () => {
    renderWithProviders(
      <InboxTaskStatusActions
        status={InboxTaskStatus.DONE}
        inputsEnabled={true}
        canDelay={true}
        intentPrefix="inbox-task"
      />,
    );

    expect(buttons()).toEqual([
      ["Reactivate", "inbox-task-reactivate"],
      ["Delay by 1 Day", "inbox-task-delay-1-day"],
      ["Delay by 1 Week", "inbox-task-delay-1-week"],
      ["Delay by 1 Month", "inbox-task-delay-1-month"],
    ]);
  });

  it("offers nothing while the inputs are off", () => {
    renderWithProviders(
      <InboxTaskStatusActions
        status={InboxTaskStatus.NOT_STARTED}
        inputsEnabled={false}
        canDelay={true}
      />,
    );

    for (const button of screen.getAllByRole("button")) {
      expect(button).toBeDisabled();
    }
  });
});

describe("inboxTaskStatusMoves", () => {
  it("says where each move leads", () => {
    expect(
      inboxTaskStatusMoves(InboxTaskStatus.NOT_STARTED).map((m) => [
        m.text,
        m.to,
      ]),
    ).toEqual([
      ["Mark Done", InboxTaskStatus.DONE],
      ["Mark Not Done", InboxTaskStatus.NOT_DONE],
      ["Start", InboxTaskStatus.IN_PROGRESS],
      ["Block", InboxTaskStatus.BLOCKED],
    ]);
    expect(
      inboxTaskStatusMoves(InboxTaskStatus.BLOCKED).map((m) => m.to),
    ).toEqual([
      InboxTaskStatus.DONE,
      InboxTaskStatus.NOT_DONE,
      InboxTaskStatus.IN_PROGRESS,
      InboxTaskStatus.NOT_STARTED,
    ]);
    expect(inboxTaskStatusMoves(InboxTaskStatus.DONE)).toEqual([
      {
        intent: "reactivate",
        text: "Reactivate",
        to: InboxTaskStatus.NOT_STARTED,
      },
    ]);
  });
});
