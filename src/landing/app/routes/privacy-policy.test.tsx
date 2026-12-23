import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import PrivacyPolicy, { meta } from "~/routes/privacy-policy";

describe("the privacy policy", () => {
  it("is titled", () => {
    expect(meta()).toEqual([{ title: "Privacy Policy | Thrive" }]);
  });

  it("names who controls the personal information", () => {
    render(<PrivacyPolicy />);

    expect(
      screen.getByText(
        /Example Ltd \(CIF 12345678\), 1 Example Street, Example City, provides Thrive/u,
      ),
    ).toBeInTheDocument();
  });

  it("links the merchant of record's policy and mails support", () => {
    render(<PrivacyPolicy />);

    expect(
      screen.getByRole("link", { name: "privacy policy" }),
    ).toHaveAttribute("href", "https://example.com/privacy");
    expect(
      screen.getByRole("link", { name: "support@example.com" }),
    ).toHaveAttribute("href", "mailto:support@example.com");
  });

  it("numbers its sections in order", () => {
    render(<PrivacyPolicy />);
    const numbers = screen
      .getAllByRole("heading", { level: 2 })
      .map((heading) => parseInt(heading.textContent ?? "", 10));

    expect(numbers).toEqual(numbers.map((_, index) => index + 1));
  });
});
