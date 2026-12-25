import { NamedEntityTag } from "@jupiter/webapi-client";
import { fireEvent, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import {
  SearchToolFilterFields,
  type SearchToolFilterFieldsProps,
} from "#/core/common/sub/search/components/search-tool-filter-fields";
import { aFieldError } from "#/core/infra/action-result";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";
import { renderWithProviders } from "#/core/testing/render";

function input(name: string): HTMLInputElement {
  return document.querySelector<HTMLInputElement>(`input[name='${name}']`)!;
}

function props(
  overrides: Partial<SearchToolFilterFieldsProps> = {},
): SearchToolFilterFieldsProps {
  return {
    topLevelInfo: makeTopLevelInfo(),
    isBigScreen: true,
    inputsEnabled: true,
    actionResult: undefined,
    searchLimit: "10",
    setSearchLimit: vi.fn(),
    searchIncludeArchived: false,
    setSearchIncludeArchived: vi.fn(),
    searchFilterEntityTags: [NamedEntityTag.HABIT],
    setSearchFilterEntityTags: vi.fn(),
    searchFilterCreatedTimeAfter: "2026-01-01",
    setSearchFilterCreatedTimeAfter: vi.fn(),
    searchFilterCreatedTimeBefore: "",
    setSearchFilterCreatedTimeBefore: vi.fn(),
    searchFilterLastModifiedTimeAfter: "",
    setSearchFilterLastModifiedTimeAfter: vi.fn(),
    searchFilterLastModifiedTimeBefore: "",
    setSearchFilterLastModifiedTimeBefore: vi.fn(),
    searchFilterArchivedTimeAfter: "",
    setSearchFilterArchivedTimeAfter: vi.fn(),
    searchFilterArchivedTimeBefore: "",
    setSearchFilterArchivedTimeBefore: vi.fn(),
    ...overrides,
  };
}

describe("SearchToolFilterFields", () => {
  it("shows the filters it is given", async () => {
    renderWithProviders(
      <SearchToolFilterFields
        {...props({ actionResult: aFieldError("/offset", "Too far") })}
      />,
    );

    expect(await screen.findByText("Too far")).toBeTruthy();
    expect(input("limit").value).toBe("10");
    expect(input("includeArchived").checked).toBe(false);
    expect(input("filterEntityTags").value).toBe(NamedEntityTag.HABIT);
    expect(input("filterCreatedTimeAfter").value).toBe("2026-01-01");
  });

  it("hands each change on to its setter", async () => {
    const given = props();
    const { user } = renderWithProviders(<SearchToolFilterFields {...given} />);

    await user.type(await screen.findByRole("spinbutton"), "0");
    expect(given.setSearchLimit).toHaveBeenLastCalledWith("100");
    await user.click(screen.getByRole("switch", { name: "Include Archived" }));
    expect(given.setSearchIncludeArchived).toHaveBeenCalledWith(true);

    const dates: Array<[string, keyof SearchToolFilterFieldsProps]> = [
      ["filterCreatedTimeAfter", "setSearchFilterCreatedTimeAfter"],
      ["filterCreatedTimeBefore", "setSearchFilterCreatedTimeBefore"],
      ["filterLastModifiedTimeAfter", "setSearchFilterLastModifiedTimeAfter"],
      ["filterLastModifiedTimeBefore", "setSearchFilterLastModifiedTimeBefore"],
      ["filterArchivedTimeAfter", "setSearchFilterArchivedTimeAfter"],
      ["filterArchivedTimeBefore", "setSearchFilterArchivedTimeBefore"],
    ];
    for (const [name, setter] of dates) {
      fireEvent.change(input(name), { target: { value: "2026-03-04" } });
      expect(given[setter]).toHaveBeenCalledWith("2026-03-04");
    }
  });

  it("locks the filters when inputs are off", async () => {
    renderWithProviders(
      <SearchToolFilterFields {...props({ inputsEnabled: false })} />,
    );

    expect(await screen.findByRole("spinbutton")).toHaveAttribute("readonly");
    expect(input("filterArchivedTimeBefore")).toBeDisabled();
    expect(screen.getByRole("switch")).toBeDisabled();
  });
});
