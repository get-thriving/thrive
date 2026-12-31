import type { EmailTask } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { emailTaskNiceName } from "#/core/push_integrations/sub/email/task";

describe("emailTaskNiceName", () => {
  it("says whom to answer and about what", () => {
    expect(
      emailTaskNiceName({
        from_name: "Bob",
        from_address: "bob@example.com",
        subject: "Lunch",
      } as EmailTask),
    ).toBe("Respond to message from Bob <bob@example.com> about Lunch");
  });
});
