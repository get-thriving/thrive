import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { Tag } from "@jupiter/webapi-client";

import { TagTag } from "#/core/common/sub/tags/component/tag-tag";
import { renderWithProviders } from "#/core/testing/render";

describe("TagTag", () => {
  it("names the tag, as it is written", async () => {
    renderWithProviders(<TagTag tag={{ name: "health" } as Tag} />);

    expect(await screen.findByText("#health")).toBeTruthy();
  });
});
