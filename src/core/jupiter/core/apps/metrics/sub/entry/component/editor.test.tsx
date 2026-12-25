import type { Contact, Tag } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { MetricEntryEditor } from "#/core/apps/metrics/sub/entry/component/editor";
import { aMetricEntry } from "#/core/apps/metrics/testing/metric-entry";
import { aFieldError } from "#/core/infra/action-result";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

const HEALTH = { ref_id: "9", name: "Health" } as Tag;
const GRACE = { ref_id: "5", name: "Grace" } as Contact;

function input(name: string): HTMLInputElement {
  return document.querySelector<HTMLInputElement>(`input[name='${name}']`)!;
}

function show(inputsEnabled: boolean) {
  return renderWithProviders(
    <MetricEntryEditor
      metricEntry={aMetricEntry("3")}
      tags={[HEALTH]}
      contacts={[GRACE]}
      allTags={[HEALTH]}
      allContacts={[GRACE]}
      inputsEnabled={inputsEnabled}
      topLevelInfo={makeTopLevelInfo()}
      actionResult={aFieldError("/value", "Not a number")}
    />,
  );
}

describe("MetricEntryEditor", () => {
  it("edits when an entry was collected and what it was", async () => {
    show(true);

    expect(await screen.findByText("Not a number")).toBeTruthy();
    expect(input("collectionTime").value).toBe("2026-06-12");
    expect(input("value").value).toBe("72.5");
    expect(input("tags").value).toBe("Health");
    expect(input("contacts_names").value).toBe("Grace");
    expect(screen.getByText(/Collected/u)).toBeTruthy();
    expect(screen.getByRole("button", { name: "Save" })).toHaveAttribute(
      "value",
      "update",
    );
  });

  it("offers no save, and changes nothing, when inputs are off", async () => {
    show(false);

    await screen.findByText("Properties");
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
    expect(input("collectionTime")).toBeDisabled();
    expect(input("value").readOnly).toBe(true);
  });
});
