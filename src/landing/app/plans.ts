// What Thrive costs, as the landing page says it. The prices themselves live
// in Stripe (infra/stripe, ADR 0024) and in the terms (terms-conditions.tsx):
// keep the three in step.

/** How long a new account or instance can be used before paying. */
export const TRIAL_DAYS = 30;

export interface Plan {
  id: string;
  /** What runs it: we do, or you do. */
  kind: "Cloud" | "Self-hosted";
  name: string;
  /** In US dollars, before tax. */
  price: number;
  per: "month" | "year";
  details: string[];
}

export const PLANS: Plan[] = [
  {
    id: "cloud-monthly",
    kind: "Cloud",
    name: "Monthly",
    price: 5,
    per: "month",
    details: [
      "One account, everything Thrive does",
      "Web, macOS, iOS, Android and CLI",
      "Cancel any time",
    ],
  },
  {
    id: "cloud-yearly",
    kind: "Cloud",
    name: "Yearly",
    price: 50,
    per: "year",
    details: [
      "One account, everything Thrive does",
      "Two months free compared to monthly",
      "Switch between monthly and yearly any time",
    ],
  },
  {
    id: "self-hosted-yearly",
    kind: "Self-hosted",
    name: "Yearly license",
    price: 50,
    per: "year",
    details: [
      "One instance, up to five people",
      "Your server, your data",
      "No account with us needed",
    ],
  },
];

/** "US$5", the way the page writes a price. */
export function formatPrice(price: number): string {
  return `US$${price}`;
}

/** The lowest price of the cloud plans, for "from US$5 a month". */
export const CLOUD_FROM = PLANS[0];
