import { act, fireEvent, render, screen } from "@testing-library/react";
import { createMemoryRouter, RouterProvider } from "react-router";
import { describe, expect, it, vi } from "vitest";

import type { StrataCommandGroup } from "#/core/infra/component/layout/strata-command-group";
import { StrataCommands } from "#/core/infra/component/layout/strata-commands";
import { StrataCommandsRegistry } from "#/core/infra/component/layout/strata-commands-registry";
import { aStrataCommand } from "#/core/infra/testing/strata-command";
import { DEFAULT_KEY_BINDINGS } from "#/core/infra/strata/strata-key-defaults";
import { Providers } from "#/core/testing/render";

vi.mock("#/core/infra/component/use-strata-key-bindings", () => ({
  useStrataKeyBindings: () => DEFAULT_KEY_BINDINGS,
}));

function show(groups: StrataCommandGroup[]) {
  const registry = new StrataCommandsRegistry();
  const commandsOf = vi.spyOn(registry, "commandsOf").mockReturnValue(groups);
  const router = createMemoryRouter(
    [
      {
        path: "*",
        Component: () => (
          <Providers>
            <StrataCommands registry={registry} />
            <section data-strata-column data-focused="true">
              page
            </section>
          </Providers>
        ),
      },
    ],
    { initialEntries: ["/habits/3"] },
  );
  render(<RouterProvider router={router} />);
  return { registry, commandsOf, router };
}

function press(key: string) {
  act(() => {
    fireEvent.keyDown(window, { key });
  });
}

function menu(): HTMLElement | null {
  return screen.queryByRole("dialog", { name: "Run an action of the column" });
}

function labelOf(name: string): string {
  return screen
    .getByRole("button", { name })
    .querySelector("[data-strata-command-label]")!
    .getAttribute("data-strata-command-label")!;
}

function typeLabel(name: string) {
  for (const letter of labelOf(name)) {
    press(letter);
  }
}

describe("StrataCommands", () => {
  it("lists the column's actions on x, and runs the one whose label is typed", async () => {
    const archive = vi.fn();
    show([
      {
        title: "Habit",
        menu: true,
        commands: [
          aStrataCommand({ id: "archive", label: "Archive", run: archive }),
          aStrataCommand({ id: "suspend", label: "Suspend" }),
        ],
      },
    ]);
    await screen.findByText("page");

    press("x");
    expect(menu()).not.toBeNull();
    typeLabel("Archive");

    expect(archive).toHaveBeenCalledOnce();
    expect(menu()).toBeNull();
  });

  it("runs an action on a click too", async () => {
    const archive = vi.fn();
    show([
      {
        title: "Habit",
        menu: true,
        commands: [aStrataCommand({ label: "Archive", run: archive })],
      },
    ]);
    await screen.findByText("page");

    press("x");
    fireEvent.click(screen.getByRole("button", { name: "Archive" }));
    expect(archive).toHaveBeenCalledOnce();
  });

  it("does not open for a column with nothing to do", async () => {
    show([]);
    await screen.findByText("page");

    press("x");
    expect(menu()).toBeNull();
  });

  it("opens the choices of an action, and goes back from them on Escape", async () => {
    const weekly = vi.fn();
    show([
      {
        title: "Habit",
        menu: false,
        commands: [
          aStrataCommand({
            id: "period",
            label: "Period",
            choices: [
              aStrataCommand({ id: "daily", label: "Daily" }),
              aStrataCommand({ id: "weekly", label: "Weekly", run: weekly }),
            ],
          }),
        ],
      },
    ]);
    await screen.findByText("page");

    press("x");
    typeLabel("Period");
    expect(screen.getByText("type a choice of Period")).toBeTruthy();

    press("Escape");
    expect(screen.queryByRole("button", { name: "Weekly" })).toBeNull();
    expect(menu()).not.toBeNull();
    typeLabel("Period");
    typeLabel("Weekly");
    expect(weekly).toHaveBeenCalledOnce();

    press("x");
    press("Escape");
    expect(menu()).toBeNull();
  });

  it("searches the choices of a long list, and runs the one the cursor is on", async () => {
    const chosen = vi.fn();
    show([
      {
        title: "Habit",
        menu: false,
        commands: [
          aStrataCommand({
            id: "tags",
            label: "Tags",
            searchable: true,
            choices: [
              aStrataCommand({ id: "health", label: "Health" }),
              aStrataCommand({ id: "home", label: "Home" }),
              aStrataCommand({ id: "work", label: "Work", run: chosen }),
              aStrataCommand({ id: "hobby", label: "Hobby" }),
            ],
          }),
        ],
      },
    ]);
    await screen.findByText("page");

    press("x");
    typeLabel("Tags");
    press("o");
    expect(
      document
        .querySelector("[data-strata-commands-found]")!
        .getAttribute("data-strata-commands-found"),
    ).toBe("3");
    press("r");
    press("Enter");
    expect(chosen).toHaveBeenCalledOnce();
  });

  it("stays open for an action that is done a few times in a row", async () => {
    const wider = vi.fn();
    show([
      {
        title: "Layout",
        menu: false,
        commands: [
          aStrataCommand({
            id: "wider",
            label: "Wider",
            stays: true,
            run: wider,
          }),
        ],
      },
    ]);
    await screen.findByText("page");

    press("x");
    typeLabel("Wider");
    typeLabel("Wider");
    expect(wider).toHaveBeenCalledTimes(2);
    expect(menu()).not.toBeNull();
  });

  it("follows the column's actions as they change, and leaves on another page", async () => {
    const { registry, commandsOf, router } = show([
      {
        title: "Habit",
        menu: true,
        commands: [aStrataCommand({ label: "Archive" })],
      },
    ]);
    await screen.findByText("page");

    press("x");
    commandsOf.mockReturnValue([
      {
        title: "Habit",
        menu: true,
        commands: [aStrataCommand({ label: "Unarchive" })],
      },
    ]);
    act(() => registry.changed());
    expect(screen.getByRole("button", { name: "Unarchive" })).toBeTruthy();

    await act(async () => {
      await router.navigate("/habits/4");
    });
    expect(menu()).toBeNull();
  });
});
