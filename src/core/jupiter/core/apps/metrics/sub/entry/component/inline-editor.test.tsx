import type { Contact, Tag } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { MetricEntryInlineEditor } from "#/core/apps/metrics/sub/entry/component/inline-editor";
import { aMetricEntry } from "#/core/apps/metrics/testing/metric-entry";
import { renderWithProviders } from "#/core/testing/render";
import { recordPosts } from "#/core/testing/route-page";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

const PATH = "/app/workspace/apps/metrics/1/entries/3";
const HEALTH = { ref_id: "9", name: "Health" } as Tag;
const GRACE = { ref_id: "5", name: "Grace" } as Contact;

function input(name: string): HTMLInputElement {
  return document.querySelector<HTMLInputElement>(`input[name='${name}']`)!;
}

function show(inputsEnabled = true) {
  const posts = recordPosts({ theType: "no-error-some-data", data: {} });
  const rendered = renderWithProviders(
    <MetricEntryInlineEditor
      action={PATH}
      metricEntry={aMetricEntry("3")}
      tags={[HEALTH]}
      contacts={[GRACE]}
      allTags={[HEALTH]}
      allContacts={[GRACE]}
      inputsEnabled={inputsEnabled}
      topLevelInfo={makeTopLevelInfo()}
    />,
    { path: PATH, action: posts.action },
  );
  return { ...rendered, posts };
}

describe("MetricEntryInlineEditor", () => {
  it("shows when the entry was collected and what it was, with no Save", async () => {
    show();

    await screen.findByRole("spinbutton", { name: "Value" });
    expect(input("collectionTime").value).toBe("2026-06-12");
    expect(input("value").value).toBe("72.5");
    expect(input("tags").value).toBe("Health");
    expect(input("contacts_names").value).toBe("Grace");
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
  });

  it("saves the value on Enter, as its row alone", async () => {
    const { user, posts } = show();

    await screen.findByRole("spinbutton", { name: "Value" });
    await user.clear(input("value"));
    await user.type(input("value"), "70{Enter}");

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "value", value: "70" });
    expect(posts.all).toHaveLength(1);
  });

  it("holds an empty value", async () => {
    const { user, posts } = show();

    await screen.findByRole("spinbutton", { name: "Value" });
    await user.clear(input("value"));
    await user.keyboard("{Enter}");

    await expect
      .poll(() =>
        document
          .querySelector("[data-inline-row='value']")!
          .getAttribute("data-inline-state"),
      )
      .toBe("held");
    expect(posts.all).toHaveLength(0);
  });

  it("changes nothing when inputs are off", async () => {
    show(false);

    await screen.findByRole("spinbutton", { name: "Value" });
    expect(input("collectionTime")).toBeDisabled();
    expect(input("value")).toBeDisabled();
  });
});
