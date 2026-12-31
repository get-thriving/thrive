import { company } from "~/company";
import { LegalPage } from "~/components/legal-page";
import { landingLinks } from "~/landing-links";

export function meta() {
  return [{ title: "Terms & Conditions | Thrive" }];
}

// The text of the terms, as published before this site replaced the old one, with
// the sections about paying added. What those say Thrive does (prices, trial,
// grace, read-only, cancelling) is what ADR 0024 and the code do, so change them
// together.
export default function TermsConditions() {
  return (
    <LegalPage
      title="Terms & Conditions"
      effectiveDate="12 December 2026"
      intro="Welcome to Thrive. By using our app, you agree to these Terms of Service (“Terms”). Please read them carefully."
      sections={[
        {
          heading: "1. Acceptance of Terms",
          blocks: [
            `Thrive is provided by ${company.name} (CIF ${company.id}), ${company.address} (“we”, “us”).`,
            "By accessing or using our app, you agree to be bound by these Terms and our Privacy Policy. If you do not agree, please do not use our app.",
          ],
        },
        {
          heading: "2. Use of the App",
          blocks: [
            "You agree to:",
            [
              "Use the app only for lawful purposes.",
              "Not engage in activities that disrupt or harm the app’s functionality or other users’ experiences.",
              "Provide accurate and complete information when creating an account.",
            ],
          ],
        },
        {
          heading: "3. Account Responsibilities",
          blocks: [
            "You are responsible for:",
            [
              "Maintaining the confidentiality of your account credentials.",
              "All activities conducted under your account.",
            ],
            "Please notify us immediately if you suspect unauthorized use of your account.",
          ],
        },
        {
          heading: "4. Free Trial and Read-Only Access",
          blocks: [
            "A new hosted account, and a new self-hosted instance, can be used free for 30 days. No payment details are needed to start.",
            "When a trial or a paid license ends, and any grace period after it has passed, the account or instance becomes read-only. You can still sign in, see your data, archive and remove it, change settings and pay, but you cannot add or change anything else until there is a license again. Your data is not deleted because a trial or a license ended.",
          ],
        },
        {
          heading: "5. Plans and Prices",
          blocks: [
            "Thrive sells:",
            [
              "A hosted plan for one account, at US$5 per month or US$50 per year.",
              "A self-hosted license for one instance and up to five people, at US$50 per year.",
            ],
            "Prices do not include taxes. Any tax that applies is added and shown before you pay.",
            "Subscriptions renew automatically at the end of each month or year, and the payment method you gave is charged, until you cancel. If we change a price, we will tell you before the new price applies to a renewal of yours.",
            "If a renewal payment fails, it is tried again. You keep full access for a grace period after the end of what you paid for: 15 days for the hosted plan and 30 days for a self-hosted license. After that, read-only access applies.",
          ],
        },
        {
          heading: "6. Payments Through Link",
          blocks: [
            "Our purchases are sold through Link. Sold through Link, LLC, a Stripe company, is the merchant of record: it takes your payment, charges any tax and sends your receipts and invoices. Your card statement shows a charge beginning with LINK.COM*.",
            <>
              When you buy, Link’s{" "}
              <a href={landingLinks.linkTerms}>terms of service</a> and{" "}
              <a href={landingLinks.linkPrivacy}>privacy policy</a> apply to the
              payment, along with these Terms.
            </>,
          ],
        },
        {
          heading: "7. Changing and Cancelling a Subscription",
          blocks: [
            <>
              You can cancel at any time. For the hosted plan, go to the Billing
              page in the app and open billing management. For a self-hosted
              license,{" "}
              <a href={landingLinks.manageSelfHostedSubscription}>
                manage your subscription
              </a>{" "}
              with the email address you bought it with. You can also manage a
              purchase through Link.
            </>,
            "Cancelling stops the next renewal. You keep what you paid for until the end of the current month or year, followed by the grace period above.",
            "If you switch the hosted plan between monthly and yearly, the change takes effect at once, and you are credited for the unused part of the old plan.",
            "Closing your hosted account cancels its subscription immediately.",
          ],
        },
        {
          heading: "8. Refunds",
          blocks: [
            "Except as set out in this section, payments are not refunded, including for a month or year that you used only in part.",
            "Nothing in these Terms takes away a right you have under consumer law, such as a right to withdraw from a purchase within 14 days where that right applies.",
            <>
              Link also has its own{" "}
              <a href={landingLinks.linkRefunds}>refund policy</a>. It may
              refund a purchase within 60 days of it, for example if it was not
              delivered, was not as described, or was charged twice or without
              your permission. Where Link’s policy is more generous than ours,
              Link’s applies.
            </>,
            "To ask for a refund, contact Link or write to us at the address under Contact Us. When a payment is refunded in full, the license it paid for is revoked.",
          ],
        },
        {
          heading: "9. Self-Hosted Licenses",
          blocks: [
            "A self-hosted license is a file, sent to the email address you gave, which an admin adds to your instance. Each renewal comes with a new file to add. The instance checks the file itself.",
            "A license is for one instance and the number of people it names. Do not share or resell the license file. What you may do with the source code of Thrive is governed by the license in its source repository.",
          ],
        },
        {
          heading: "10. Intellectual Property",
          blocks: [
            <>
              The source code of Thrive is published in its{" "}
              <a href={landingLinks.source}>source repository</a>, and the
              license there governs what you may do with it.
            </>,
            "The Thrive name and logo, this website and the hosted service belong to us or our licensors. You may not copy or resell them without our written consent.",
            "What you put into Thrive remains yours.",
          ],
        },
        {
          heading: "11. Limitation of Liability",
          blocks: [
            "To the extent permitted by law, Thrive is not liable for any indirect, incidental, or consequential damages arising from your use of the app.",
          ],
        },
        {
          heading: "12. Termination",
          blocks: [
            "We reserve the right to suspend or terminate your access to the app if you violate these Terms or engage in unlawful activities. Termination may occur without prior notice.",
          ],
        },
        {
          heading: "13. Changes to Terms",
          blocks: [
            "We may update these Terms from time to time. Any changes will be posted here with an updated effective date. Continued use of the app after changes constitutes acceptance of the new Terms.",
          ],
        },
        {
          heading: "14. Governing Law",
          blocks: [
            "These Terms are governed by and construed in accordance with the laws of Romania. If you use Thrive as a consumer, you also keep the protections that the law of the country where you live gives you.",
          ],
        },
        {
          heading: "15. Contact Us",
          blocks: [
            `${company.name}, CIF ${company.id}, ${company.address}.`,
            <>
              If you have any questions or concerns about these Terms, please
              contact us at:{" "}
              <a href={landingLinks.supportMailto}>
                {landingLinks.supportEmail}
              </a>
            </>,
          ],
        },
      ]}
    />
  );
}
