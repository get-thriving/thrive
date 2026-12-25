import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ReadOnlyField } from "#/core/infra/component/read-only-field";
import { renderWithProviders } from "#/core/testing/render";

describe("ReadOnlyField", () => {
  it("shows a labelled value that cannot be changed", async () => {
    renderWithProviders(
      <ReadOnlyField id="email" label="Email" value="ada@example.com" />,
    );

    const field = (await screen.findByLabelText("Email")) as HTMLInputElement;
    expect(field.value).toBe("ada@example.com");
    expect(field.readOnly).toBe(true);
    expect(field.disabled).toBe(true);
  });
});
