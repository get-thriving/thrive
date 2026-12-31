import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { PublishOwnerTypeChip } from "#/core/common/sub/publish/components/publish-owner-type-chip";
import { entityLinkStd } from "#/core/common/entity-link";
import { renderWithProviders } from "#/core/testing/render";

describe("PublishOwnerTypeChip", () => {
  it("names the kind of entity that is published", async () => {
    renderWithProviders(
      <PublishOwnerTypeChip owner={entityLinkStd("BigPlan", "3")} />,
    );

    expect(await screen.findByText("Big Plan")).toBeTruthy();
  });
});
