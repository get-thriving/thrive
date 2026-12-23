import { renderHook } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import type { StrataCommand } from "#/core/infra/component/layout/strata-command";
import { StrataCommandsContext } from "#/core/infra/component/layout/strata-commands-context";
import { StrataCommandsRegistry } from "#/core/infra/component/layout/strata-commands-registry";
import { useStrataCommands } from "#/core/infra/component/layout/use-strata-commands";

describe("useStrataCommands", () => {
  it("offers the latest commands while on screen, and takes them back after", () => {
    const registry = new StrataCommandsRegistry();
    const unregister = vi.fn();
    const register = vi
      .spyOn(registry, "register")
      .mockImplementation(() => unregister);
    const changed = vi.fn();
    registry.subscribe(changed);
    const element = document.createElement("div");
    const first = [{ id: "a" }] as StrataCommand[];
    const second = [{ id: "b" }] as StrataCommand[];

    const { rerender, unmount } = renderHook(
      ({ commands }) =>
        useStrataCommands(
          () => element,
          () => commands,
        ),
      {
        initialProps: { commands: first },
        wrapper: ({ children }) => (
          <StrataCommandsContext.Provider value={registry}>
            {children}
          </StrataCommandsContext.Provider>
        ),
      },
    );
    rerender({ commands: second });

    expect(register).toHaveBeenCalledTimes(1);
    const source = register.mock.calls[0][0];
    expect(source.element()).toBe(element);
    expect(source.commands()).toBe(second);
    expect(changed).toHaveBeenCalledTimes(2);

    expect(unregister).not.toHaveBeenCalled();
    unmount();
    expect(unregister).toHaveBeenCalledTimes(1);
  });

  it("does nothing outside the columns", () => {
    expect(() =>
      renderHook(() =>
        useStrataCommands(
          () => null,
          () => [],
        ),
      ),
    ).not.toThrow();
  });
});
