import { render } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { StrataColorVariables } from "#/core/infra/component/strata-color-variables";
import { strataColorVariablesCss } from "#/core/infra/component/strata-tokens";

describe("StrataColorVariables", () => {
  it("puts the variables of both schemes in the document", () => {
    const { container } = render(<StrataColorVariables />);

    expect(container.querySelector("style")?.innerHTML).toBe(
      strataColorVariablesCss(),
    );
  });
});
