// A command of the Strata menus for a test (ADR 0027): an action that does
// nothing, unless the test says otherwise.
import type { StrataCommand } from "#/core/infra/component/layout/strata-command";
import { StrataCommandKind } from "#/core/infra/component/layout/strata-command-kind";

export function aStrataCommand(
  overrides: Partial<StrataCommand> = {},
): StrataCommand {
  return {
    id: overrides.label ?? "do",
    label: "Do",
    kind: StrataCommandKind.ACTION,
    disabled: false,
    current: false,
    danger: false,
    choices: [],
    detail: null,
    searchable: false,
    stays: false,
    ruleBefore: false,
    run: () => {},
    ...overrides,
  };
}
