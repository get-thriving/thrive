import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { MetricName } from "@jupiter/webapi-client";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors } from "#/core/testing/route-page";
import { aMetric as someMetric } from "#/core/apps/metrics/testing/metric";
import { aTag } from "#/core/common/sub/tags/testing/tag";
import * as page from "#/core/apps/metrics/routes/metrics";
import { openDefaultBranch } from "#/core/infra/open-default-branch.server";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

vi.mock("#/core/infra/open-default-branch.server", () => ({
  openDefaultBranch: vi.fn(),
}));

const PATH = "/app/workspace/apps/metrics";

function aMetric(refId: string, ownerRefId: string) {
  return { metric: { ref_id: refId }, owner: { ref_id: ownerRefId } };
}

describe("the metrics page", () => {
  it("loads the metrics and their tags", async () => {
    const entries = [aMetric("1", "bob")];
    apiClient.metrics.metricFind.mockResolvedValue({ entries } as never);
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);

    expect(await page.loader(loaderArgs(PATH))).toEqual({
      entries,
      allTags: [],
    });
  });

  it("opens the user's own first metric, else the first one", async () => {
    const entries = [aMetric("1", "bob"), aMetric("2", "ada")];
    apiClient.metrics.metricFind.mockResolvedValue({ entries } as never);
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);

    await page.loader(loaderArgs(PATH));
    const pick = vi.mocked(openDefaultBranch).mock.calls[0][3];

    expect(pick("2026-06-15" as never, "ada")).toBe(`${PATH}/2`);
    expect(pick("2026-06-15" as never, "carol")).toBe(`${PATH}/1`);
  });

  it("opens nothing when there are no metrics", async () => {
    apiClient.metrics.metricFind.mockResolvedValue({ entries: [] } as never);
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);

    await page.loader(loaderArgs(PATH));
    const pick = vi.mocked(openDefaultBranch).mock.calls[0][3];

    expect(pick("2026-06-15" as never, "ada")).toBeUndefined();
  });
});

describe("the metrics page, shown", () => {
  const ADA = { ref_id: "1", name: "Ada" };
  const WEIGHT = {
    metric: someMetric("m1", { is_key: true }),
    tags: [aTag("t1", "Health")],
    owner: ADA,
  };
  const STEPS = {
    metric: someMetric("m2", { name: "Steps" as MetricName }),
    tags: [],
    owner: ADA,
  };

  function show(path = PATH, entries: object[] = [WEIGHT, STEPS]) {
    return renderRoute(page, {
      path,
      pattern: PATH,
      loaderData: { entries, allTags: [aTag("t1", "Health")] },
      children: [{ path: ":id", Component: () => null }],
    });
  }

  it("lists the metrics with their tags", async () => {
    show();

    const weight = await screen.findByRole("link", { name: /Weight/u });
    expect(weight.getAttribute("href")?.split("?")[0]).toBe(
      "/app/workspace/apps/metrics/m1",
    );
    expect(weight).toHaveTextContent("Health");
    expect(screen.getByRole("link", { name: /Steps/u })).toBeTruthy();
  });

  it("marks a metric whose tasks wait for a sync", async () => {
    show(PATH, [
      {
        ...WEIGHT,
        metric: someMetric("m1", {
          sync_pending_since: "2026-06-02T09:00:00Z" as never,
        }),
      },
      STEPS,
    ]);

    await screen.findByRole("link", { name: /Weight/u });
    expect(
      [...document.querySelectorAll("[data-metric-sync-pending]")].map((chip) =>
        chip.getAttribute("data-metric-sync-pending"),
      ),
    ).toEqual(["m1"]);
  });

  it("keeps the metrics with a tag picked", async () => {
    show(`${PATH}?metrics[tags]=t1`);

    expect(await screen.findByRole("link", { name: /Weight/u })).toBeTruthy();
    expect(screen.queryByRole("link", { name: /Steps/u })).toBeNull();
  });

  it("says to make one when there are none", async () => {
    show(PATH, []);

    expect(
      await screen.findByText(
        "There are no metrics to show. You can create a new metric.",
      ),
    ).toBeTruthy();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error loading the metrics! Please try again!",
  });
});
