import { screen } from "@testing-library/react";
import { expect, it } from "vitest";

import { InitiativeMetaText } from "#/core/apps/initiatives/component/meta-text";
import { renderWithProviders } from "#/core/testing/render";

it("is strong only when asked to be", async () => {
  renderWithProviders(
    <>
      <InitiativeMetaText>by 1 Mar</InitiativeMetaText>
      <InitiativeMetaText strong>90</InitiativeMetaText>
    </>,
  );

  // The style is a class of its own.
  const plain = (await screen.findByText("by 1 Mar")).className;
  expect(screen.getByText("90").className).not.toBe(plain);
});
