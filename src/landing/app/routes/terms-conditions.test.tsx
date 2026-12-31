import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { PLANS, TRIAL_DAYS } from "~/plans";
import TermsConditions, { meta } from "~/routes/terms-conditions";

describe("the terms and conditions", () => {
  it("are titled", () => {
    expect(meta()).toEqual([{ title: "Terms & Conditions | Thrive" }]);
  });

  it("name who provides Thrive", () => {
    render(<TermsConditions />);

    expect(
      screen.getByText(
        /Thrive is provided by Example Ltd \(CIF 12345678\), 1 Example Street, Example City/u,
      ),
    ).toBeInTheDocument();
  });

  it("give the trial and every price the page asks", () => {
    const { container } = render(<TermsConditions />);
    const text = container.textContent ?? "";

    expect(text).toContain(`free for ${TRIAL_DAYS} days`);
    for (const plan of PLANS) {
      expect(text, plan.id).toContain(`US$${plan.price} per ${plan.per}`);
    }
  });

  it("link the merchant of record's terms and the store", () => {
    render(<TermsConditions />);

    expect(
      screen.getByRole("link", { name: "terms of service" }),
    ).toHaveAttribute("href", "https://example.com/terms");
    expect(screen.getByRole("link", { name: "refund policy" })).toHaveAttribute(
      "href",
      "https://example.com/refunds",
    );
    expect(
      screen
        .getAllByRole("link")
        .some(
          (link) =>
            link.getAttribute("href") ===
            "https://app.example.com/app/public/store/self-hosted/manage",
        ),
    ).toBe(true);
  });

  it("number their sections in order", () => {
    render(<TermsConditions />);
    const numbers = screen
      .getAllByRole("heading", { level: 2 })
      .map((heading) => parseInt(heading.textContent ?? "", 10));

    expect(numbers).toEqual(numbers.map((_, index) => index + 1));
  });
});
