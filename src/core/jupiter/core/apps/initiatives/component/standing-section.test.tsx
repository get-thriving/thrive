import { InitiativeStatus } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { InitiativeStandingSection } from "#/core/apps/initiatives/component/standing-section";
import {
  TODAY,
  anInitiative,
} from "#/core/apps/initiatives/testing/initiative";
import { renderWithProviders } from "#/core/testing/render";
import { recordPosts } from "#/core/testing/route-page";

const PATH = "/app/workspace/apps/initiatives/1";

function show(status: InitiativeStatus, inputsEnabled = true) {
  const posts = recordPosts({ theType: "no-error-some-data", data: {} });
  const rendered = renderWithProviders(
    <InitiativeStandingSection
      action={PATH}
      initiative={anInitiative("1", "Health", { status })}
      measures={[]}
      today={TODAY}
      inputsEnabled={inputsEnabled}
    />,
    { path: PATH, action: posts.action },
  );
  return { ...rendered, posts };
}

describe("InitiativeStandingSection", () => {
  it("saves the status that is picked", async () => {
    const { user, posts } = show(InitiativeStatus.IN_PROGRESS);

    await user.click(await screen.findByRole("button", { name: "Finished" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({
        intent: "row",
        row: "status",
        status: InitiativeStatus.FINISHED,
      });
  });

  it("offers to start one whose start has come, until it is", async () => {
    const { user, posts } = show(InitiativeStatus.NOT_STARTED);

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Its start, 1 Jan 2026, has come and it is not started.",
    );
    await user.click(screen.getByRole("button", { name: "Start it" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({ row: "status", status: InitiativeStatus.IN_PROGRESS });
    expect(screen.queryByRole("alert")).toBeNull();
  });

  it("offers nothing that can't be changed", async () => {
    show(InitiativeStatus.NOT_STARTED, false);

    expect(
      await screen.findByRole("button", { name: "Not started" }),
    ).toBeDisabled();
    expect(screen.queryByRole("alert")).toBeNull();
  });
});
