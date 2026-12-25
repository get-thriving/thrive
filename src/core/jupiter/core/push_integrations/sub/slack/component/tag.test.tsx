import type { SlackTask } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { SlackTaskTag } from "#/core/push_integrations/sub/slack/component/tag";
import { renderWithProviders } from "#/core/testing/render";

describe("SlackTaskTag", () => {
  it("names the message to answer, on a channel or in a DM", () => {
    renderWithProviders(
      <>
        <SlackTaskTag
          slackTask={{ user: "bob", channel: "general" } as SlackTask}
        />
        <SlackTaskTag
          slackTask={{ user: "carol", channel: null } as SlackTask}
        />
      </>,
    );

    expect(
      screen.getByText("Respond to @bob on channel #general"),
    ).toBeTruthy();
    expect(screen.getByText("Respond to @carol in DM")).toBeTruthy();
  });
});
