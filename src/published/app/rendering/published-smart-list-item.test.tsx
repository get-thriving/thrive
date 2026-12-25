import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { aSmartListItem } from "@jupiter/core/apps/smart_lists/testing/smart-list-item";
import { renderWithProviders } from "@jupiter/core/testing/render";

import { PublishedSmartListItemView } from "~/rendering/published-smart-list-item";

describe("PublishedSmartListItemView", () => {
  it("shows the item and its note, to read only", async () => {
    renderWithProviders(
      <PublishedSmartListItemView
        item={aSmartListItem("1")}
        genericTags={[]}
        contacts={[]}
        location={null}
        note={null}
      />,
    );

    const name = await screen.findByDisplayValue("Read Middlemarch");
    expect(name).toBeDisabled();
    expect(screen.getByText("No note.")).toBeTruthy();
  });
});
