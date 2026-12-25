import { describe, expect, it } from "vitest";

import {
  autocompleteSingleLineSx,
  entityLinkAutocompleteSx,
  entityLinkSelectRootSx,
} from "#/core/common/component/autocomplete/sx";

describe("autocomplete styles", () => {
  it("keeps the chosen values of a field on one line", () => {
    expect(
      autocompleteSingleLineSx["& .MuiAutocomplete-inputRoot"].flexWrap,
    ).toBe("nowrap");
    expect(
      entityLinkAutocompleteSx(true)["& .MuiAutocomplete-inputRoot"].flexWrap,
    ).toBe("nowrap");
  });

  it("lets a field alone on its line take it all, and others share it", () => {
    expect(entityLinkAutocompleteSx(true).maxWidth).toBe("100%");
    expect(entityLinkAutocompleteSx(false).maxWidth).toBe("14rem");
  });

  it("lets a field shrink beside the others", () => {
    expect(entityLinkSelectRootSx).toMatchObject({ minWidth: 0, flex: 1 });
  });
});
