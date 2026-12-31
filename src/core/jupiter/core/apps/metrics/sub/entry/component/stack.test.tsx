import type { Contact, EntityName, Tag } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { MetricEntryStack } from "#/core/apps/metrics/sub/entry/component/stack";
import { aMetricEntry } from "#/core/apps/metrics/testing/metric-entry";
import { renderWithProviders } from "#/core/testing/render";

const ENTRY = aMetricEntry("1");
const OTHER = aMetricEntry("2", { value: 70 });

function show() {
  return renderWithProviders(
    <MetricEntryStack
      entries={[ENTRY, OTHER]}
      changes={
        new Map([[ENTRY.ref_id, { arrow: "⬆", diff: "+2.50", good: false }]])
      }
      linkOf={(entry) => `/metric/x/${entry.ref_id}`}
      tagsOf={(entry) =>
        entry === ENTRY
          ? [{ ref_id: "t1", name: "Home" as EntityName } as Tag]
          : []
      }
      contactsOf={(entry) =>
        entry === OTHER
          ? [{ ref_id: "c1", name: "Ana Cruz" as EntityName } as Contact]
          : []
      }
    />,
  );
}

describe("MetricEntryStack", () => {
  it("links each entry, with how it moved, its tags and its contacts", async () => {
    show();

    const links = await screen.findAllByRole("link");
    expect(links.map((link) => link.getAttribute("href"))).toEqual([
      "/metric/x/1",
      "/metric/x/2",
    ]);
    expect(links[0]).toHaveTextContent("72.5 at 2026-06-12");
    expect(screen.getByText("⬆ +2.50").style.color).toBe("red");
    expect(links[0]).toHaveTextContent("Home");
    expect(links[1]).toHaveTextContent("Ana Cruz");
    expect(links[1]).not.toHaveTextContent("⬆");
  });
});
