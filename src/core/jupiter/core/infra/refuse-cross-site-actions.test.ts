// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import {
  isCrossSiteRequest,
  refuseCrossSiteActions,
} from "#/core/infra/refuse-cross-site-actions";

const APP = "https://app.example.org";

function aRequest(
  path: string,
  {
    method = "POST",
    headers = {},
  }: { method?: string; headers?: Record<string, string> } = {},
): Request {
  return new Request(`${APP}${path}`, { method, headers });
}

async function run(
  request: Request,
): Promise<{ response: Response; ran: boolean }> {
  const next = vi.fn().mockResolvedValue(new Response("done"));
  const args = { request } as Parameters<typeof refuseCrossSiteActions>[0];
  try {
    const response = (await refuseCrossSiteActions(args, next)) as Response;
    return { response, ran: next.mock.calls.length > 0 };
  } catch (thrown) {
    return { response: thrown as Response, ran: next.mock.calls.length > 0 };
  }
}

describe("which requests come from another site", () => {
  it.each([
    [{ Origin: APP }, false],
    [{ Origin: APP, "Sec-Fetch-Site": "same-origin" }, false],
    [{}, false],
    [{ "Sec-Fetch-Site": "none" }, false],
    [{ Origin: "https://evil.example.net" }, true],
    [{ Origin: "http://app.example.org" }, true],
    [{ Origin: "https://app.example.org:8443" }, true],
    [{ Origin: "null" }, true],
    [{ "Sec-Fetch-Site": "cross-site" }, true],
    [
      {
        Origin: "https://published.example.org",
        "Sec-Fetch-Site": "same-site",
      },
      true,
    ],
  ])("%o is from another site: %s", (headers, crossSite) => {
    expect(isCrossSiteRequest(aRequest("/x", { headers }))).toBe(crossSite);
  });
});

describe("refusing posts from other sites", () => {
  it("refuses another site's post, before the action runs", async () => {
    const { response, ran } = await run(
      aRequest("/app/lifecycle/logout", {
        headers: { Origin: "https://evil.example.net" },
      }),
    );

    expect(ran).toBe(false);
    expect(response.status).toBe(403);
  });

  it("refuses a sign-in code another site posts", async () => {
    const { response, ran } = await run(
      aRequest("/app/lifecycle/init/google/native", {
        headers: { "Sec-Fetch-Site": "cross-site" },
      }),
    );

    expect(ran).toBe(false);
    expect(response.status).toBe(403);
  });

  it("lets the app's own pages post", async () => {
    const { response, ran } = await run(
      aRequest("/app/lifecycle/logout", {
        headers: { Origin: APP, "Sec-Fetch-Site": "same-origin" },
      }),
    );

    expect(ran).toBe(true);
    expect(await response.text()).toBe("done");
  });

  it("lets Apple post its sign-in back", async () => {
    const { ran } = await run(
      aRequest("/app/lifecycle/init/apple/ready", {
        headers: {
          Origin: "https://appleid.apple.com",
          "Sec-Fetch-Site": "cross-site",
        },
      }),
    );

    expect(ran).toBe(true);
  });

  it("leaves reading alone, from wherever", async () => {
    const { ran } = await run(
      aRequest("/app/workspace", {
        method: "GET",
        headers: { "Sec-Fetch-Site": "cross-site" },
      }),
    );

    expect(ran).toBe(true);
  });
});
