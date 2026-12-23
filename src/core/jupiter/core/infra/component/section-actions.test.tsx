import { WorkspaceFeature } from "@jupiter/webapi-client";
import { screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import {
  ActionMultipleSpread,
  ActionSingle,
  ButtonSingle,
  FilterFewOptionsCompact,
  FilterFewOptionsSpread,
  FilterManyOptions,
  FilterOptionSeparator,
  NavMultipleCompact,
  NavMultipleSpread,
  NavSeparator,
  NavSingle,
  SectionActions,
  type ActionDesc,
} from "#/core/infra/component/section-actions";
import { StrataSectionFormContext } from "#/core/infra/component/strata-section-form-context";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";
import { renderWithProviders } from "#/core/testing/render";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

const TOP = makeTopLevelInfo({
  workspace: aWorkspace([WorkspaceFeature.VACATIONS]),
});

function show(
  actions: ActionDesc[],
  options: { inputsEnabled?: boolean; formId?: string; path?: string } = {},
) {
  const ui = (
    <SectionActions
      id="habits-actions"
      topLevelInfo={TOP}
      inputsEnabled={options.inputsEnabled ?? true}
      actions={actions}
    />
  );
  return renderWithProviders(
    options.formId === undefined ? (
      ui
    ) : (
      <StrataSectionFormContext.Provider value={options.formId}>
        {ui}
      </StrataSectionFormContext.Provider>
    ),
    {
      path: options.path ?? "/habits",
      routes: [{ path: "/habits/new", Component: () => <p>new habit</p> }],
    },
  );
}

describe("SectionActions", () => {
  it("leads to a page, unless its feature is off", async () => {
    const { user } = show([
      NavSingle({ text: "New", link: "/habits/new" }),
      NavSingle({
        text: "Trips",
        link: "/vacations",
        gatedOn: WorkspaceFeature.VACATIONS,
      }),
    ]);

    await user.click(await screen.findByRole("link", { name: "New" }));
    expect(await screen.findByText("new habit")).toBeTruthy();
    expect(screen.queryByRole("link", { name: "Trips" })).toBeNull();
  });

  it("sends an intent with the form of its section", async () => {
    show(
      [
        ActionSingle({ text: "Save", value: "update" }),
        ActionMultipleSpread({
          actions: [
            ActionSingle({ text: "Done", value: "done" }),
            ActionSingle({ text: "Skip", value: "skip", form: "other" }),
          ],
        }),
      ],
      { formId: "details-form" },
    );

    const save = await screen.findByRole("button", { name: "Save" });
    expect(save).toHaveAttribute("type", "submit");
    expect(save).toHaveAttribute("name", "intent");
    expect(save).toHaveAttribute("value", "update");
    expect(save).toHaveAttribute("form", "details-form");
    expect(screen.getByRole("button", { name: "Done" })).toHaveAttribute(
      "form",
      "details-form",
    );
    expect(screen.getByRole("button", { name: "Skip" })).toHaveAttribute(
      "form",
      "other",
    );
  });

  it("does what a button says, and nothing while inputs are off", async () => {
    const onClick = vi.fn();
    const { user, unmount } = show([ButtonSingle({ text: "Copy", onClick })]);

    await user.click(await screen.findByRole("button", { name: "Copy" }));
    expect(onClick).toHaveBeenCalledOnce();
    unmount();

    show([ButtonSingle({ text: "Copy", onClick })], { inputsEnabled: false });
    expect(await screen.findByRole("button", { name: "Copy" })).toBeDisabled();
  });

  it("lays out several places side by side", async () => {
    show([
      NavMultipleSpread({
        navs: [
          NavSingle({ text: "List", link: "/habits" }),
          NavSeparator(),
          NavSingle({ text: "Board", link: "/habits/board" }),
        ],
      }),
    ]);

    expect(await screen.findByRole("link", { name: "List" })).toBeTruthy();
    expect(screen.getByRole("link", { name: "Board" })).toBeTruthy();
  });

  it("folds several places into a menu, the highlighted one in front", async () => {
    const { user } = show([
      NavMultipleCompact({
        navs: [
          NavSingle({ text: "List", link: "/habits" }),
          NavSingle({ text: "Board", link: "/habits/board", highlight: true }),
        ],
      }),
    ]);

    expect(await screen.findByRole("link", { name: "Board" })).toBeTruthy();
    const more = screen.getByRole("button", { name: "More places" });
    expect(more).toHaveAttribute("aria-expanded", "false");
    await user.click(more);
    expect(more).toHaveAttribute("aria-expanded", "true");
    expect(screen.getByRole("menuitem", { name: "List" })).toHaveAttribute(
      "href",
      "/habits",
    );
  });

  it("filters by one of a few options, the chosen one on", async () => {
    const onSelect = vi.fn();
    const { user } = show([
      FilterFewOptionsSpread(
        "Period",
        "daily",
        [
          { value: "daily", text: "Daily" },
          { value: "weekly", text: "Weekly" },
        ],
        onSelect,
      ),
    ]);

    const daily = await screen.findByRole("button", { name: "Daily" });
    expect(daily.className).toContain("contained");
    await user.click(screen.getByRole("button", { name: "Weekly" }));
    expect(onSelect).toHaveBeenCalledWith("weekly");
  });

  it("hides a filter with a single option to choose", async () => {
    show([
      ButtonSingle({ text: "Copy", onClick: () => {} }),
      FilterFewOptionsSpread(
        "Period",
        "daily",
        [{ value: "daily", text: "Daily" }],
        () => {},
      ),
    ]);

    await screen.findByRole("button", { name: "Copy" });
    expect(screen.queryByRole("button", { name: "Daily" })).toBeNull();
  });

  it("filters by one of a few options from a select", async () => {
    const onSelect = vi.fn();
    const { user } = show([
      FilterFewOptionsCompact(
        "Period",
        "daily",
        [
          { value: "daily", text: "Daily" },
          { value: "weekly", text: "Weekly" },
        ],
        onSelect,
      ),
    ]);

    await user.click(await screen.findByRole("combobox", { name: "Period" }));
    await user.click(screen.getByRole("option", { name: "Weekly" }));
    expect(onSelect).toHaveBeenCalledWith("weekly");
  });

  it("filters by any of many options", async () => {
    const onSelect = vi.fn();
    const { user } = show([
      FilterManyOptions(
        "Tags",
        [
          { value: "health", text: "Health" },
          FilterOptionSeparator(),
          { value: "work", text: "Work" },
        ],
        ["health"],
        onSelect,
      ),
    ]);

    const field = await screen.findByRole("combobox", { name: "Tags" });
    await user.click(field);
    const listbox = screen.getByRole("listbox");
    await user.click(within(listbox).getByRole("option", { name: /Work/u }));
    expect(onSelect).toHaveBeenCalledWith(["health", "work"]);
  });
});
