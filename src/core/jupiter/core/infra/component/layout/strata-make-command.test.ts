import { describe, expect, it, vi } from "vitest";

import { StrataCommandKind } from "#/core/infra/component/layout/strata-command-kind";
import { strataMakeCommand } from "#/core/infra/component/layout/strata-make-command";

describe("strataMakeCommand", () => {
  it("fills in what the command does not say", () => {
    const run = vi.fn();

    expect(
      strataMakeCommand({
        id: "archive",
        label: "Archive",
        kind: StrataCommandKind.ACTION,
        run,
        danger: true,
      }),
    ).toEqual({
      id: "archive",
      label: "Archive",
      kind: StrataCommandKind.ACTION,
      run,
      disabled: false,
      current: false,
      danger: true,
      choices: [],
      detail: null,
      searchable: false,
      stays: false,
      ruleBefore: false,
    });
  });
});
