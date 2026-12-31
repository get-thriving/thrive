import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import { itExplainsLoadErrors } from "@jupiter/core/testing/route-page";
import {
  aGenerationExtraInfo,
  anEmailTask,
} from "@jupiter/core/push_integrations/testing/push-task";
import type { ADate } from "@jupiter/webapi-client";

import * as page from "~/routes/app/workspace/push-integrations/email-tasks";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

describe("the email tasks", () => {
  it("lists those not archived", async () => {
    apiClient.pushIntegrations.emailTaskFind.mockResolvedValue({
      entries: [{ ref_id: "t" }],
    } as never);

    expect(
      await page.loader(
        loaderArgs("/app/workspace/push-integrations/email-tasks"),
      ),
    ).toEqual([{ ref_id: "t" }]);
    expect(apiClient.pushIntegrations.emailTaskFind).toHaveBeenCalledWith({
      allow_archived: false,
      include_inbox_task: false,
    });
  });
});

describe("the email tasks, shown", () => {
  const PATH = "/app/workspace/push-integrations/email-tasks";

  it("links to each, with when it is for", async () => {
    renderRoute(page, {
      path: PATH,
      loaderData: [
        {
          email_task: anEmailTask("t", {
            generation_extra_info: aGenerationExtraInfo({
              actionable_date: "2026-06-10" as ADate,
              due_date: "2026-06-20" as ADate,
            }),
          }),
        },
        { email_task: anEmailTask("u") },
      ],
    });

    const links = await screen.findAllByRole("link", {
      name: /Respond to message from Ann <ann@example.com> about The quarterly report/,
    });
    expect(links.map((l) => l.getAttribute("href"))).toEqual([
      `${PATH}/t`,
      `${PATH}/u`,
    ]);
    expect(screen.getByText("Actionable From 10/06/2026")).toBeTruthy();
    expect(screen.getByText("Due At 20/06/2026")).toBeTruthy();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error loading the email tasks! Please try again!",
  });
});
