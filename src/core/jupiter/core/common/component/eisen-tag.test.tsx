import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { Eisen } from "@jupiter/webapi-client";

import { EisenTag } from "#/core/common/component/eisen-tag";
import { renderWithProviders } from "#/core/testing/render";

describe("EisenTag", () => {
  it("names the value, in a colour of its own", async () => {
    renderWithProviders(
      <>
        <EisenTag eisen={Eisen.IMPORTANT} />
        <EisenTag eisen={Eisen.URGENT} />
      </>,
    );

    expect(
      (await screen.findByText("Important")).closest(".MuiChip-root")!
        .className,
    ).toContain("MuiChip-colorSuccess");
    expect(
      (await screen.findByText("Urgent")).closest(".MuiChip-root")!.className,
    ).toContain("MuiChip-colorWarning");
  });
});
