import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import CheckComponent from "#/core/infra/component/check";

describe("CheckComponent", () => {
  it("ticks what is done and crosses what is not", () => {
    render(
      <>
        <CheckComponent isDone label="Walk" />
        <CheckComponent isDone={false} label="Run" />
      </>,
    );

    expect(screen.getByText("Walk ✅")).toBeTruthy();
    expect(screen.getByText("Run ✗")).toBeTruthy();
  });
});
