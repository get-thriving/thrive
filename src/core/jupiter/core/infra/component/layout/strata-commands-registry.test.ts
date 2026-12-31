import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import type { StrataCommand } from "#/core/infra/component/layout/strata-command";
import { StrataCommandKind } from "#/core/infra/component/layout/strata-command-kind";
import { StrataCommandsRegistry } from "#/core/infra/component/layout/strata-commands-registry";
import { strataMakeCommand } from "#/core/infra/component/layout/strata-make-command";

function commandsNamed(...labels: string[]): StrataCommand[] {
  return labels.map((label) =>
    strataMakeCommand({
      id: label,
      label,
      kind: StrataCommandKind.ACTION,
      run: () => {},
    }),
  );
}

describe("StrataCommandsRegistry", () => {
  beforeEach(() => {
    vi.spyOn(Element.prototype, "getClientRects").mockImplementation(function (
      this: Element,
    ) {
      return (this.closest("[hidden]") === null
        ? [{}]
        : []) as unknown as DOMRectList;
    });
  });

  afterEach(() => {
    vi.restoreAllMocks();
    document.body.innerHTML = "";
  });

  it("tells the menu when a source may have changed, until it stops listening", () => {
    const registry = new StrataCommandsRegistry();
    const listener = vi.fn();
    const stop = registry.subscribe(listener);

    registry.changed();
    stop();
    registry.changed();

    expect(listener).toHaveBeenCalledTimes(1);
  });

  it("gives a column's commands under their sections, in page order", () => {
    document.body.innerHTML = `
      <section data-strata-column id="column">
        <header><span data-strata-title>Walk</span><span id="header"></span></header>
        <div data-strata-section data-strata-section-title="Notes"><span id="notes"></span></div>
        <div data-strata-section data-strata-section-title="Hidden" hidden><span id="hidden"></span></div>
        <section data-strata-column><span id="nested"></span></section>
      </section>`;
    const registry = new StrataCommandsRegistry();
    const at = (id: string) => () => document.getElementById(id);
    registry.register({
      element: at("notes"),
      commands: () => commandsNamed("Add note"),
    });
    registry.register({
      element: at("header"),
      commands: () => commandsNamed("Archive"),
    });
    registry.register({
      element: at("hidden"),
      commands: () => commandsNamed("Nope"),
    });
    registry.register({
      element: at("nested"),
      commands: () => commandsNamed("Inner"),
    });
    const gone = registry.register({
      element: at("header"),
      commands: () => commandsNamed("Gone"),
    });
    registry.register({
      element: () => null,
      commands: () => commandsNamed("Nowhere"),
    });
    gone();

    const groups = registry.commandsOf(document.getElementById("column")!);

    expect(
      groups.map((group) => [
        group.title,
        group.commands.map((it) => it.label),
      ]),
    ).toEqual([
      ["Walk", ["Archive"]],
      ["Notes", ["Add note"]],
    ]);
  });

  it("titles a column with no name of its own", () => {
    document.body.innerHTML =
      '<section data-strata-column id="column"><span id="a"></span></section>';
    const registry = new StrataCommandsRegistry();
    registry.register({
      element: () => document.getElementById("a"),
      commands: () => commandsNamed("Run"),
    });

    expect(
      registry.commandsOf(document.getElementById("column")!)[0].title,
    ).toBe("Column");
  });
});
