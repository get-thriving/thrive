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
import { OnAPhone } from "#/core/testing/on-a-phone";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";
import { renderWithProviders } from "#/core/testing/render";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

const TOP = makeTopLevelInfo({
  workspace: aWorkspace([WorkspaceFeature.VACATIONS]),
});

function show(
  actions: ActionDesc[],
  options: {
    inputsEnabled?: boolean;
    formId?: string;
    path?: string;
    phone?: boolean;
  } = {},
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
      wrapper: options.phone ? OnAPhone : undefined,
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

  it("leaves out what is for a feature the workspace has off", async () => {
    show([
      ActionSingle({
        text: "Book",
        value: "book",
        gatedOn: WorkspaceFeature.VACATIONS,
      }),
      ActionMultipleSpread({
        actions: [
          ActionSingle({ text: "Done", value: "done" }),
          ActionSingle({
            text: "To book",
            value: "book",
            gatedOn: WorkspaceFeature.VACATIONS,
          }),
        ],
      }),
      ButtonSingle({
        text: "Copy",
        onClick: () => {},
        gatedOn: WorkspaceFeature.VACATIONS,
      }),
      FilterFewOptionsSpread(
        "Show",
        "all",
        [
          { value: "all", text: "All" },
          {
            value: "plans",
            text: "Plans",
            gatedOn: WorkspaceFeature.BIG_PLANS,
          },
          {
            value: "trips",
            text: "Trips",
            gatedOn: WorkspaceFeature.VACATIONS,
          },
        ],
        () => {},
      ),
    ]);

    expect(await screen.findByRole("button", { name: "Done" })).toBeTruthy();
    expect(screen.getByRole("button", { name: "Plans" })).toBeTruthy();
    for (const name of ["Book", "To book", "Copy", "Trips"]) {
      expect(screen.queryByRole("button", { name })).toBeNull();
    }
  });

  it("shows nothing for a filter all of whose options are off", async () => {
    show([
      ButtonSingle({ text: "Copy", onClick: () => {} }),
      FilterFewOptionsCompact(
        "Show",
        "trips",
        [
          {
            value: "trips",
            text: "Trips",
            gatedOn: WorkspaceFeature.VACATIONS,
          },
        ],
        () => {},
      ),
    ]);

    await screen.findByRole("button", { name: "Copy" });
    expect(screen.queryByRole("combobox", { name: "Show" })).toBeNull();
  });

  it("drops the separators at the ends of a menu and the ones next to each other", async () => {
    const { user } = show([
      NavMultipleCompact({
        navs: [
          NavSeparator(),
          NavSingle({ text: "List", link: "/habits" }),
          NavSeparator(),
          NavSingle({
            text: "Trips",
            link: "/vacations",
            gatedOn: WorkspaceFeature.VACATIONS,
          }),
          NavSeparator(),
          NavSingle({ text: "Board", link: "/habits/board" }),
          NavSeparator(),
        ],
      }),
    ]);

    await user.click(
      await screen.findByRole("button", { name: "More places" }),
    );
    const menu = screen.getByRole("menu");
    expect(
      within(menu)
        .getAllByRole("menuitem")
        .map((item) => item.textContent),
    ).toEqual(["List", "Board"]);
    expect(within(menu).getAllByRole("separator")).toHaveLength(1);
  });

  it("closes the menu of places on a click elsewhere", async () => {
    const { user } = show([
      ButtonSingle({ text: "Copy", onClick: () => {} }),
      NavMultipleCompact({
        navs: [
          NavSingle({ text: "List", link: "/habits" }),
          NavSingle({ text: "Board", link: "/habits/board" }),
        ],
      }),
    ]);

    const more = await screen.findByRole("button", { name: "More places" });
    await user.click(more);
    expect(more).toHaveAttribute("aria-expanded", "true");
    await user.click(screen.getByRole("button", { name: "Copy" }));
    expect(more).toHaveAttribute("aria-expanded", "false");
  });

  it("shortens a long label on a phone, but not a short one", async () => {
    show(
      [
        ButtonSingle({ text: "Archive everything", onClick: () => {} }),
        ButtonSingle({ text: "Copy", onClick: () => {} }),
      ],
      { phone: true },
    );

    expect(
      await screen.findByRole("button", { name: "Archiv..." }),
    ).toBeTruthy();
    expect(screen.getByRole("button", { name: "Copy" })).toBeTruthy();
  });
});
