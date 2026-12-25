import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { Pricing } from "~/components/pricing";
import { PLANS } from "~/plans";

function planCard(id: string) {
  return document.getElementById(`plan-${id}`)!;
}

describe("the pricing", () => {
  it("shows every plan with its price", () => {
    render(<Pricing />);

    for (const plan of PLANS) {
      const card = planCard(plan.id);
      expect(within(card).getByRole("heading")).toHaveTextContent(plan.name);
      expect(card).toHaveTextContent(`US$${plan.price}/ ${plan.per}`);
      for (const detail of plan.details) {
        expect(within(card).getByText(detail)).toBeInTheDocument();
      }
    }
  });

  it("starts a trial of a cloud plan in the app", () => {
    render(<Pricing />);

    expect(
      within(planCard("cloud-monthly")).getByRole("link", {
        name: "Start free trial",
      }),
    ).toHaveAttribute("href", "https://app.example.com/app/workspace");
  });

  it("buys a self-hosted license in the store", () => {
    render(<Pricing />);

    expect(
      within(planCard("self-hosted-yearly")).getByRole("link", {
        name: "Buy a license",
      }),
    ).toHaveAttribute(
      "href",
      "https://app.example.com/app/public/store/self-hosted",
    );
  });

  it("gives the trial and points to the terms", () => {
    render(<Pricing />);

    expect(screen.getByText(/Try it free for 30 days/u)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "terms" })).toHaveAttribute(
      "href",
      "/terms-conditions",
    );
  });
});
