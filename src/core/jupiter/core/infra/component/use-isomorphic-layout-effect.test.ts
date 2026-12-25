import { useLayoutEffect } from "react";
import { describe, expect, it } from "vitest";

import { useIsomorphicLayoutEffect } from "#/core/infra/component/use-isomorphic-layout-effect";

describe("useIsomorphicLayoutEffect", () => {
  it("is the layout effect in the browser", () => {
    expect(useIsomorphicLayoutEffect).toBe(useLayoutEffect);
  });
});
