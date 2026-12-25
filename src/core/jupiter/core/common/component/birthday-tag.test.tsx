import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { Birthday } from "@jupiter/webapi-client";

import { BirthdayTag } from "#/core/common/component/birthday-tag";
import { renderWithProviders } from "#/core/testing/render";

describe("BirthdayTag", () => {
  it("says when the birthday is", async () => {
    renderWithProviders(<BirthdayTag birthday={"12 Mar" as Birthday} />);

    expect(await screen.findByText("Birthday is on 12 Mar")).toBeTruthy();
  });

  it("says what the day is, when it is not a birthday", async () => {
    renderWithProviders(
      <BirthdayTag birthday={"12 Mar" as Birthday} label="Anniversary" />,
    );

    expect(await screen.findByText("Anniversary is on 12 Mar")).toBeTruthy();
  });
});
