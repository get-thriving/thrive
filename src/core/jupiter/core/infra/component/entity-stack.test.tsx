import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { EntityStack, EntityStack2 } from "#/core/infra/component/entity-stack";
import { renderWithProviders } from "#/core/testing/render";

describe("EntityStack", () => {
  it("holds the entities, with or without a stack around them", async () => {
    renderWithProviders(
      <>
        <EntityStack>
          <p>Walk</p>
        </EntityStack>
        <EntityStack2 id="habits">
          <p>Run</p>
        </EntityStack2>
      </>,
    );

    expect(await screen.findByText("Walk")).toBeTruthy();
    expect(screen.getByText("Run").closest("#habits")).not.toBeNull();
  });
});
