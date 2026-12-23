import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { EntityId, Tag } from "@jupiter/webapi-client";

import { TagsFilterPicker } from "#/core/common/sub/tags/component/tags-filter-picker";
import { renderWithProviders } from "#/core/testing/render";

const TAGS = [
  { ref_id: "1", name: "health" },
  { ref_id: "2", name: "work" },
] as Tag[];

describe("TagsFilterPicker", () => {
  it("shows the tags chosen by name, and gives back the ids picked", async () => {
    const onChange = vi.fn();
    const { user } = renderWithProviders(
      <TagsFilterPicker
        allTags={TAGS}
        value={["1" as EntityId, "gone" as EntityId]}
        onChange={onChange}
        inputsEnabled
      />,
    );

    expect(await screen.findByText("health")).toBeTruthy();
    await user.click(screen.getByRole("combobox", { name: "Tags" }));
    await user.click(screen.getByRole("option", { name: "work" }));
    expect(onChange).toHaveBeenCalledWith(["1", "2"]);
  });
});
