import { screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { WorkspaceFeature } from "@jupiter/webapi-client";

import { SyncTargetSelect } from "#/core/common/component/sync-target-select";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";
import { renderWithProviders } from "#/core/testing/render";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

describe("SyncTargetSelect", () => {
  it("offers what the workspace has turned on, and sends what is chosen", async () => {
    const { user } = renderWithProviders(
      <form>
        <SyncTargetSelect
          topLevelInfo={makeTopLevelInfo({
            workspace: aWorkspace([WorkspaceFeature.CHORES]),
          })}
          labelId="targets"
          label="Targets"
          name="targets"
          readOnly={false}
        />
      </form>,
    );

    await user.click(await screen.findByRole("combobox"));
    const options = within(screen.getByRole("listbox"));
    expect(options.queryByRole("option", { name: "Chores" })).toBeNull();
    await user.click(options.getByRole("option", { name: "Habits" }));

    const form = document.querySelector("form")!;
    expect(new FormData(form).get("targets")).toBe("habits");
  });
});
