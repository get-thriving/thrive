import { describe, expect, it } from "vitest";

import { CLOUD_FROM, PLANS, TRIAL_DAYS, formatPrice } from "~/plans";

describe("the plans", () => {
  it("write a price in US dollars", () => {
    expect(formatPrice(5)).toBe("US$5");
  });

  it("say what each costs, cloud first", () => {
    expect(
      PLANS.map((plan) => [plan.id, plan.kind, plan.price, plan.per]),
    ).toEqual([
      ["cloud-monthly", "Cloud", 5, "month"],
      ["cloud-yearly", "Cloud", 50, "year"],
      ["self-hosted-yearly", "Self-hosted", 50, "year"],
    ]);
  });

  it("start the cloud from its cheapest plan", () => {
    const cloud = PLANS.filter((plan) => plan.kind === "Cloud");

    expect(CLOUD_FROM.kind).toBe("Cloud");
    expect(CLOUD_FROM.price).toBe(Math.min(...cloud.map((p) => p.price)));
  });

  it("each say something of their own", () => {
    for (const plan of PLANS) {
      expect(plan.details.length).toBeGreaterThan(0);
      expect(new Set(plan.details).size).toBe(plan.details.length);
    }
  });

  it("give a trial of 30 days", () => {
    expect(TRIAL_DAYS).toBe(30);
  });
});
