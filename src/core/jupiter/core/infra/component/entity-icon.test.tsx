import type { EntityIcon } from "@jupiter/webapi-client";
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import EntityIconComponent from "#/core/infra/component/entity-icon";

describe("EntityIconComponent", () => {
  it("shows the icon", () => {
    render(<EntityIconComponent icon={"🏃" as EntityIcon} />);

    expect(screen.getByText("🏃")).toBeTruthy();
  });
});
