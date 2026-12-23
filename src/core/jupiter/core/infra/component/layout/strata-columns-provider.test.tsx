import { act, fireEvent, render, screen } from "@testing-library/react";
import { useContext } from "react";
import { createMemoryRouter, Outlet, RouterProvider } from "react-router";
import { describe, expect, it, vi } from "vitest";

import { StrataColumnsContext } from "#/core/infra/component/layout/strata-columns-context";
import { StrataColumnsProvider } from "#/core/infra/component/layout/strata-columns-provider";
import { strataCloseFocusedColumn } from "#/core/infra/component/layout/strata-close-focused-column";
import { strataOpenColumnMenu } from "#/core/infra/component/layout/strata-open-column-menu";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { DEFAULT_KEY_BINDINGS } from "#/core/infra/strata/strata-key-defaults";
import { Providers } from "#/core/testing/render";

vi.mock("#/core/infra/component/use-strata-key-bindings", () => ({
  useStrataKeyBindings: () => DEFAULT_KEY_BINDINGS,
}));
// The overlays have tests of their own, and take keys of their own.
vi.mock("#/core/infra/component/layout/strata-app-menu", () => ({
  StrataAppMenu: () => null,
}));
vi.mock("#/core/infra/component/layout/strata-new-menu", () => ({
  StrataNewMenu: () => null,
}));
vi.mock("#/core/infra/component/layout/strata-commands", () => ({
  StrataCommands: () => null,
}));
vi.mock("#/core/infra/component/layout/strata-map", () => ({
  StrataMap: () => null,
}));
vi.mock("#/core/infra/component/layout/strata-hints", () => ({
  StrataHints: () => null,
}));
vi.mock("#/core/infra/component/layout/strata-find", () => ({
  StrataFind: () => null,
}));
vi.mock("#/core/infra/component/layout/strata-keys-help", () => ({
  StrataKeysHelp: () => null,
}));
vi.mock("#/core/infra/component/layout/strata-footer", () => ({
  StrataFooter: () => null,
}));
vi.mock("#/core/infra/component/layout/strata-close-focused-column", () => ({
  strataCloseFocusedColumn: vi.fn(() => true),
}));
vi.mock("#/core/infra/component/layout/strata-leave-item", () => ({
  strataLeaveItem: () => false,
}));
vi.mock("#/core/infra/component/layout/strata-open-column-menu", () => ({
  strataOpenColumnMenu: vi.fn(() => true),
}));

function State() {
  const columns = useContext(StrataColumnsContext)!;
  return (
    <div>
      <p>
        at {columns.position.index + 1} of {columns.position.count}
      </p>
      <p>
        slots{" "}
        {columns.slots
          .map((slot) => `${slot.key}${slot.focused ? "*" : ""}`)
          .join(" ")}
      </p>
      <p>trunk at {columns.columnFor(DisplayType.TRUNK)?.key ?? "none"}</p>
      <p>splits {columns.splits.map((it) => it.title).join(",") || "none"}</p>
      <button onClick={() => columns.focusOut()}>out</button>
      <button onClick={() => columns.focusIn()}>in</button>
      <button onClick={() => columns.focusColumn("habits")}>to habits</button>
      <button
        onClick={() =>
          columns.registerSplit(
            { id: "notes", parentKey: "habit", title: "Notes", size: 1 },
            () => {},
          )
        }
      >
        register notes
      </button>
      <input aria-label="Field" />
    </div>
  );
}

function show(options: { phone?: boolean; at?: string } = {}) {
  const router = createMemoryRouter(
    [
      {
        path: "/",
        Component: () => (
          <Providers>
            <StrataColumnsProvider
              offsetLeft={64}
              phone={options.phone ?? false}
            >
              <State />
              <Outlet />
            </StrataColumnsProvider>
          </Providers>
        ),
        children: [
          {
            id: "habits",
            path: "habits",
            handle: { displayType: DisplayType.TRUNK },
            Component: Outlet,
            children: [
              {
                id: "habit",
                path: ":id",
                handle: { displayType: DisplayType.LEAF },
                Component: () => null,
              },
            ],
          },
        ],
      },
    ],
    { initialEntries: [options.at ?? "/habits/3"] },
  );
  render(<RouterProvider router={router} />);
}

function press(key: string, target: Element | Window = window) {
  act(() => {
    fireEvent.keyDown(target, { key });
  });
}

describe("StrataColumnsProvider", () => {
  it("lays out a column for each panel of the path, the last focused", async () => {
    show();

    expect(await screen.findByText("at 2 of 2")).toBeTruthy();
    expect(screen.getByText("slots habits habit*")).toBeTruthy();
    expect(screen.getByText("trunk at habits")).toBeTruthy();
  });

  it("moves the focus between the columns with h and l, and by asking", async () => {
    show();
    await screen.findByText("at 2 of 2");

    press("h");
    expect(screen.getByText("at 1 of 2")).toBeTruthy();
    press("h");
    expect(screen.getByText("at 1 of 2")).toBeTruthy();
    press("l");
    expect(screen.getByText("at 2 of 2")).toBeTruthy();

    fireEvent.click(screen.getByRole("button", { name: "out" }));
    expect(screen.getByText("at 1 of 2")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "in" }));
    expect(screen.getByText("at 2 of 2")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "to habits" }));
    expect(screen.getByText("slots habits* habit")).toBeTruthy();
  });

  it("does not take the keys typed into a field", async () => {
    show();
    await screen.findByText("at 2 of 2");

    press("h", screen.getByLabelText("Field"));
    expect(screen.getByText("at 2 of 2")).toBeTruthy();
  });

  it("opens a column's menu on its key, and closes the focused column on Escape", async () => {
    show();
    await screen.findByText("at 2 of 2");

    press(".");
    expect(strataOpenColumnMenu).toHaveBeenCalled();
    press("Escape");
    expect(strataCloseFocusedColumn).toHaveBeenCalled();
  });

  it("takes the keyboard out of a field to its section on Escape", async () => {
    show();
    await screen.findByText("at 2 of 2");
    const section = document.createElement("div");
    section.setAttribute("data-strata-section", "notes");
    section.tabIndex = -1;
    const field = document.createElement("input");
    section.appendChild(field);
    document.body.appendChild(section);
    field.focus();

    press("Escape", field);
    expect(document.activeElement).toBe(section);
    section.remove();
  });

  it("splits a section out into a column, when the address asks for it", async () => {
    show({ at: "/habits/3?habit[split]=notes" });
    await screen.findByText("at 2 of 2");
    expect(screen.getByText("splits none")).toBeTruthy();

    fireEvent.click(screen.getByRole("button", { name: "register notes" }));
    expect(await screen.findByText("splits Notes")).toBeTruthy();
    expect(screen.getByText("at 2 of 3")).toBeTruthy();
    expect(screen.getByText(/slots habits habit\* split:notes/u)).toBeTruthy();
  });

  it("lays out a phone as one column at a time", async () => {
    show({ phone: true });

    expect(await screen.findByText("at 2 of 2")).toBeTruthy();
    expect(screen.getByText(/slots .*habit\*/u)).toBeTruthy();
  });
});
