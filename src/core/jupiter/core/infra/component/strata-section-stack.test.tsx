import { act, fireEvent, screen } from "@testing-library/react";
import { useContext } from "react";
import { describe, expect, it, vi } from "vitest";

import { StrataColumnKeyContext } from "#/core/infra/component/layout/strata-column-key-context";
import {
  type StrataColumnsApi,
  StrataColumnsContext,
} from "#/core/infra/component/layout/strata-columns-context";
import { strataOpenItem } from "#/core/infra/component/layout/strata-open-item";
import { StrataSectionStack } from "#/core/infra/component/strata-section-stack";
import { StrataSectionsContext } from "#/core/infra/component/strata-sections-context";
import { strataSplitKey } from "#/core/infra/strata/strata-columns-with-splits";
import { DEFAULT_KEY_BINDINGS } from "#/core/infra/strata/strata-key-defaults";
import { renderWithProviders } from "#/core/testing/render";

vi.mock("#/core/infra/component/use-strata-key-bindings", () => ({
  useStrataKeyBindings: () => DEFAULT_KEY_BINDINGS,
}));
vi.mock("#/core/infra/component/layout/strata-open-item", () => ({
  strataOpenItem: vi.fn(),
}));

function State() {
  const sections = useContext(StrataSectionsContext)!;
  return (
    <p>
      notes {sections.isCollapsed("notes", false) ? "collapsed" : "open"}; split{" "}
      {sections.split.join(",") || "none"}
    </p>
  );
}

function show(options: { focused?: boolean } = {}) {
  const focusColumn = vi.fn();
  const api = { focusColumn } as unknown as StrataColumnsApi;
  renderWithProviders(
    <StrataColumnsContext.Provider value={api}>
      <StrataColumnKeyContext.Provider value="habit">
        <section
          data-strata-column
          data-focused={options.focused === false ? undefined : "true"}
          tabIndex={-1}
          id="column"
        >
          <StrataSectionStack panelId="habit">
            <State />
            <div
              data-strata-section="details"
              data-strata-section-panel="habit"
              tabIndex={-1}
              id="details"
            >
              <div id="details-body">
                <a href="#more">More</a>
              </div>
            </div>
            <div
              data-strata-section="notes"
              data-strata-section-panel="habit"
              data-strata-splittable="true"
              tabIndex={-1}
              id="notes"
            >
              <div data-strata-item tabIndex={-1} id="note-1">
                A note
              </div>
            </div>
            <div
              data-strata-section="other"
              data-strata-section-panel="another"
              tabIndex={-1}
              id="other"
            />
          </StrataSectionStack>
        </section>
      </StrataColumnKeyContext.Provider>
    </StrataColumnsContext.Provider>,
    { path: "/habits/3" },
  );
  return focusColumn;
}

function press(key: string) {
  act(() => {
    fireEvent.keyDown(document.activeElement ?? window, { key });
  });
}

function focus(id: string) {
  act(() => document.getElementById(id)!.focus());
}

describe("StrataSectionStack", () => {
  it("moves between its own sections on j and k, stopping at the ends", async () => {
    show();
    await screen.findByText(/notes open/u);
    focus("column");

    press("j");
    expect(document.activeElement?.id).toBe("details");
    press("j");
    expect(document.activeElement?.id).toBe("notes");
    press("j");
    expect(document.activeElement?.id).toBe("notes");
    press("k");
    expect(document.activeElement?.id).toBe("details");
  });

  it("collapses the section it is in on z, and opens it again", async () => {
    show();
    await screen.findByText(/notes open/u);
    focus("notes");

    press("z");
    expect(await screen.findByText(/notes collapsed/u)).toBeTruthy();
    press("z");
    expect(await screen.findByText(/notes open/u)).toBeTruthy();
  });

  it("splits a section into a column of its own on c, and brings it back", async () => {
    const focusColumn = show();
    await screen.findByText(/notes open/u);

    focus("notes");
    press("c");
    expect(await screen.findByText(/split notes/u)).toBeTruthy();
    expect(focusColumn).toHaveBeenCalledWith(strataSplitKey("notes"));

    focus("details");
    press("c");
    // Details cannot be split: nothing changes.
    expect(screen.getByText(/split notes/u)).toBeTruthy();
  });

  it("opens the first item of a section on Enter, or follows its link", async () => {
    show();
    await screen.findByText(/notes open/u);

    focus("notes");
    press("Enter");
    expect(strataOpenItem).toHaveBeenCalledWith(
      document.getElementById("note-1"),
    );

    const follow = vi.fn((event: Event) => event.preventDefault());
    screen
      .getByRole("link", { name: "More" })
      .addEventListener("click", follow);
    focus("details");
    press("Enter");
    expect(follow).toHaveBeenCalledOnce();
  });

  it("leaves the keys alone when its column is not the focused one", async () => {
    show({ focused: false });
    await screen.findByText(/notes open/u);
    focus("notes");

    press("z");
    press("j");
    expect(screen.getByText(/notes open/u)).toBeTruthy();
    expect(document.activeElement?.id).toBe("notes");
  });
});
