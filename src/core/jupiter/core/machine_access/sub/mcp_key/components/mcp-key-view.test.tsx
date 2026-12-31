import type { MCPKeySummary } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { McpKeyView } from "#/core/machine_access/sub/mcp_key/components/mcp-key-view";
import { renderWithProviders } from "#/core/testing/render";

describe("McpKeyView", () => {
  it("shows the key's name and only its last four digits", () => {
    renderWithProviders(
      <McpKeyView
        mcpKey={{ name: "Laptop", last_four_digits: "9z8y" } as MCPKeySummary}
      />,
    );

    expect(screen.getByText("Laptop")).toBeTruthy();
    expect(screen.getByText("****9z8y")).toBeTruthy();
  });
});
