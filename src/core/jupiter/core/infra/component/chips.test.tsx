import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import {
  CardBottomRightChipStack,
  CardCornerChipStack,
  CornerChip,
  FatChip,
  OwnerCornerChip,
  SlimChip,
} from "#/core/infra/component/chips";
import { renderWithProviders } from "#/core/testing/render";

describe("the chips", () => {
  it("show their labels, in the corners of a card", async () => {
    renderWithProviders(
      <>
        <SlimChip label="slim" />
        <FatChip label="fat" />
        <CardCornerChipStack>
          <CornerChip label="corner" />
        </CardCornerChipStack>
        <CardBottomRightChipStack>
          <OwnerCornerChip label="owner" />
        </CardBottomRightChipStack>
      </>,
    );

    for (const label of ["slim", "fat", "corner", "owner"]) {
      expect(await screen.findByText(label)).toBeTruthy();
    }
  });
});
