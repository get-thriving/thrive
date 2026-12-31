import type { SlackTask } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { slackTaskNiceName } from "#/core/push_integrations/sub/slack/task";

describe("slackTaskNiceName", () => {
  it("says whom to answer and where", () => {
    expect(
      slackTaskNiceName({ user: "carol", channel: "general" } as SlackTask),
    ).toBe("Respond to @carol on channel #general");
    expect(
      slackTaskNiceName({ user: "carol", channel: null } as SlackTask),
    ).toBe("Respond to @carol in DM");
  });
});
