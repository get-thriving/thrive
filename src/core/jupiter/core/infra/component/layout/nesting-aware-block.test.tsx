import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { NestingAwareBlock } from "#/core/infra/component/layout/nesting-aware-block";
import { renderWithProviders } from "#/core/testing/render";

describe("NestingAwareBlock", () => {
  it("holds the body, with room under it", async () => {
    renderWithProviders(
      <NestingAwareBlock>
        <p>Body</p>
      </NestingAwareBlock>,
    );

    const body = await screen.findByText("Body");
    expect(body.nextElementSibling).not.toBeNull();
  });
});
