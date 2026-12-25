import { screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { renderWithProviders } from "@jupiter/core/testing/render";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { itExplainsLoadErrors } from "@jupiter/core/testing/route-page";
import { OAuthGrantStatus } from "@jupiter/webapi-client";

import * as page from "~/routes/app/workspace/access";
import {
  ServicePropertiesContext,
  type ServicePropertiesClient,
} from "~/logic/config";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

describe("the access page", () => {
  it("loads the apps let in, the MCP keys and the API keys", async () => {
    apiClient.auth.oAuthGrantFind.mockResolvedValue({
      oauth_grants: [{ ref_id: "g" }],
    } as never);
    apiClient.mcpKey.mCpKeyFind.mockResolvedValue({
      mcp_keys: [{ ref_id: "m" }],
    } as never);
    apiClient.apiKey.aPiKeyFind.mockResolvedValue({
      api_keys: [{ ref_id: "a" }],
    } as never);

    expect(await page.loader(loaderArgs("/app/workspace/access"))).toEqual({
      oauthGrants: [{ ref_id: "g" }],
      mcpKeys: [{ ref_id: "m" }],
      apiKeys: [{ ref_id: "a" }],
    });
    for (const find of [
      apiClient.auth.oAuthGrantFind,
      apiClient.mcpKey.mCpKeyFind,
      apiClient.apiKey.aPiKeyFind,
    ]) {
      expect(find).toHaveBeenCalledWith({ allow_archived: false });
    }
  });
});

// The page as the loader above leaves it: its component, given what the loader
// returned, in a data router (ADR 0027).
function renderAccess(data: {
  oauthGrants?: unknown[];
  mcpKeys?: unknown[];
  apiKeys?: unknown[];
}) {
  const serviceProperties = {
    apiUrl: "https://api.example",
    mcpUrl: "https://mcp.example/mcp",
  } as ServicePropertiesClient;
  return renderWithProviders(
    <ServicePropertiesContext.Provider value={serviceProperties}>
      <page.default />
    </ServicePropertiesContext.Provider>,
    {
      path: "/app/workspace/access",
      loader: () => ({ oauthGrants: [], mcpKeys: [], apiKeys: [], ...data }),
    },
  );
}

describe("the access page", () => {
  it("says no app is connected yet, and where an assistant connects", async () => {
    renderAccess({});

    const connected = await screen.findByText("No apps are connected.");
    expect(connected).toBeTruthy();
    expect(screen.getByText("https://mcp.example/mcp")).toBeTruthy();
  });

  it("lists the MCP keys by name and their last four digits", async () => {
    renderAccess({
      mcpKeys: [{ ref_id: "7", name: "Laptop", last_four_digits: "1234" }],
    });

    const card = (await screen.findByText("Laptop")).closest("a");
    expect(card?.getAttribute("href")).toBe("/app/workspace/access/mcp-keys/7");
    expect(within(card as HTMLElement).getByText("****1234")).toBeTruthy();
    expect(
      screen.getByText("https://mcp.example/mcp/v1/YOUR_KEY_HERE/mcp"),
    ).toBeTruthy();
  });

  it("lists the apps let in and the API keys", async () => {
    renderAccess({
      oauthGrants: [
        {
          ref_id: "g",
          client_id: "claude-desktop",
          status: OAuthGrantStatus.ACTIVE,
          created_time: "2026-06-01T09:00:00Z",
        },
      ],
      apiKeys: [{ ref_id: "a", name: "Script", last_four_digits: "9876" }],
    });

    const app = (await screen.findByText("claude-desktop")).closest("a");
    expect(app?.getAttribute("href")).toBe(
      "/app/workspace/access/connected-apps/g",
    );
    const key = screen.getByText("Script").closest("a");
    expect(key?.getAttribute("href")).toBe("/app/workspace/access/api-keys/a");
  });

  it("links the API docs of this instance", async () => {
    renderAccess({});

    const docs = await screen.findByRole("link", { name: "API Documentation" });
    expect(docs.getAttribute("href")).toBe("https://api.example/redoc");
  });
});

itExplainsLoadErrors(page, {
  path: "/app/workspace/access",
  error: "There was an error loading your access! Please try again!",
});
