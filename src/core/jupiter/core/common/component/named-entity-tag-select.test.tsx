import { screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { NamedEntityTag, WorkspaceFeature } from "@jupiter/webapi-client";

import { EntityTagSelect } from "#/core/common/component/named-entity-tag-select";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";
import { renderWithProviders } from "#/core/testing/render";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

describe("EntityTagSelect", () => {
  it("offers the kinds of entity the workspace has, and says which are chosen", async () => {
    const onChange = vi.fn();
    const { user } = renderWithProviders(
      <EntityTagSelect
        topLevelInfo={makeTopLevelInfo({
          workspace: aWorkspace([WorkspaceFeature.CHORES]),
        })}
        labelId="kinds"
        label="Kinds"
        name="kinds"
        readOnly={false}
        value={[NamedEntityTag.HABIT]}
        onChange={onChange}
      />,
    );

    expect(await screen.findByText("Habit")).toBeTruthy();
    await user.click(screen.getByRole("combobox"));
    const options = within(screen.getByRole("listbox"));
    expect(options.queryByRole("option", { name: "Chore" })).toBeNull();
    await user.click(options.getByRole("option", { name: "Todo Task" }));
    expect(onChange).toHaveBeenCalledWith([
      NamedEntityTag.HABIT,
      NamedEntityTag.TODO_TASK,
    ]);
  });
});
