import type { APIKeySummary } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ApiKeyView } from "#/core/machine_access/sub/api_key/components/api-key-view";
import { renderWithProviders } from "#/core/testing/render";

describe("ApiKeyView", () => {
  it("shows the key's name and only its last four digits", () => {
    renderWithProviders(
      <ApiKeyView
        apiKey={{ name: "Backups", last_four_digits: "1a2b" } as APIKeySummary}
      />,
    );

    expect(screen.getByText("Backups")).toBeTruthy();
    expect(screen.getByText("****1a2b")).toBeTruthy();
  });
});
