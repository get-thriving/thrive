import type { EmailTask } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { EmailTaskTag } from "#/core/push_integrations/sub/email/component/tag";
import { renderWithProviders } from "#/core/testing/render";

describe("EmailTaskTag", () => {
  it("names the email to answer", () => {
    renderWithProviders(
      <EmailTaskTag
        emailTask={
          {
            from_name: "Ada",
            from_address: "ada@example.com",
            subject: "Lunch",
          } as EmailTask
        }
      />,
    );

    expect(
      screen.getByText(
        "Respond to message from Ada <ada@example.com> about Lunch",
      ),
    ).toBeTruthy();
  });
});
