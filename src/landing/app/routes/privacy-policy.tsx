import { company } from "~/company";
import { LegalPage } from "~/components/legal-page";
import { landingLinks } from "~/landing-links";

export function meta() {
  return [{ title: "Privacy Policy | Thrive" }];
}

// The text of the policy, as published before this site replaced the old one, with
// what paying adds.
export default function PrivacyPolicy() {
  return (
    <LegalPage
      title="Privacy Policy"
      effectiveDate="30 December 2026"
      intro="At Thrive, we value your privacy and are committed to protecting your personal information. This Privacy Policy explains how we collect, use, and safeguard your information."
      sections={[
        {
          heading: "1. Information We Collect",
          blocks: [
            `${company.name} (CIF ${company.id}), ${company.address}, provides Thrive and is the controller of your personal information.`,
            "We collect the following information from you when you use our app:",
            [
              "Name: Required to personalize your experience.",
              "Email Address: Used for account creation, communication, and recovery.",
              "Password: Stored securely to allow account access.",
              "What you put into Thrive: your goals, tasks, habits, journals, notes, the people and contacts you add, places and pictures.",
              "If you sign in with Google or Apple: your name and email address, and from Google your profile picture.",
              "The devices you use Thrive on: a name for each, such as “Chrome on Windows” or “Thrive on iPhone”, the kind of device, the version of the app, an identifier, and the days you first and last used it. You can see them in the app. We remove the ones you have not used for 90 days.",
              "If you turn notifications on for a device: the address its browser or the phone gives us to send them to, which ones you want and when, and a record of those we sent, kept for 90 days. We remove the address when you log out on the device.",
              "Technical information, such as your IP address and details of a request, when something goes wrong.",
            ],
            "We also use cookies to enable essential functionality of the app. One of them holds the identifier that tells us it is the same browser. They do not track you on other sites.",
          ],
        },
        {
          heading: "2. Payment Information",
          blocks: [
            <>
              Payments are handled by Stripe and by Sold through Link, LLC, the
              merchant of record. They collect your payment details, such as
              your card and billing address, under Link’s{" "}
              <a href={landingLinks.linkPrivacy}>privacy policy</a>. We never
              receive or store your card number.
            </>,
            "When you buy, we receive and keep:",
            [
              "Your email address.",
              "For a self-hosted license, the name of the person or organization it is for.",
              "Your plan, the status of your subscription and when it renews.",
              "The identifiers Stripe gives your purchases and invoices.",
              "The licenses we issued, which name who they are for.",
            ],
            "We use this to give you access, send your license, answer you and meet our legal obligations. We keep records of purchases after an account is closed, for as long as accounting, tax and dispute rules require.",
            "If you run Thrive yourself, your license is checked by your own instance, without contacting us.",
          ],
        },
        {
          heading: "3. How We Use Your Information",
          blocks: [
            "We use your information for the following purposes:",
            [
              "To provide and improve the app’s functionality.",
              "To personalize your user experience.",
              "To communicate important updates or respond to your inquiries.",
              "To take payments and manage subscriptions and licenses.",
            ],
          ],
        },
        {
          heading: "4. Information Sharing",
          blocks: [
            "We do not sell your personal information. We share it only:",
            [
              "With the providers that run parts of Thrive for us: Render (hosting and database), Google Cloud (picture storage and place search), Algolia (search), Resend (email and our contact list) and Sentry (error reports).",
              "If you turn notifications on, with the push service of your browser, which is run by its maker: Google, Mozilla, Apple or Microsoft. What a notification says is encrypted on the way, and they can't read it.",
              "If you turn them on in the mobile app, with the push service of your phone: Apple's on an iPhone or an iPad, and Google's Firebase on Android. They can read what a notification says, which may be the names of your habits.",
              "With Stripe and Sold through Link, LLC, to take payments.",
              "When the law requires it, or to protect the integrity of the app.",
            ],
            "If you publish something from Thrive, anyone with its link can see it. Apps and tools you connect to your account get the access you give them.",
          ],
        },
        {
          heading: "5. Security",
          blocks: [
            "We use industry-standard measures to protect your personal information, including encryption for passwords and secure storage.",
          ],
        },
        {
          heading: "6. Cookies",
          blocks: [
            "Our app uses cookies for essential functions, such as maintaining your session. You can disable cookies through your browser settings; however, doing so may affect app functionality.",
          ],
        },
        {
          heading: "7. Your Rights",
          blocks: [
            "You have the right to:",
            [
              "Access and update your personal information.",
              "Request the deletion of your account.",
              "Ask for a copy of your data, and object to how we use it.",
              "Complain to your data protection authority.",
            ],
            "To exercise these rights, please contact us at the email below.",
          ],
        },
        {
          heading: "8. Contact Us",
          blocks: [
            `${company.name}, CIF ${company.id}, ${company.address}.`,
            <>
              If you have any questions or concerns about this Privacy Policy,
              please contact us at:{" "}
              <a href={landingLinks.supportMailto}>
                {landingLinks.supportEmail}
              </a>
            </>,
          ],
        },
        {
          heading: "9. Changes to This Privacy Policy",
          blocks: [
            "We may update this Privacy Policy from time to time. Any changes will be posted here with an updated effective date. We encourage you to review this policy periodically.",
          ],
        },
      ]}
    />
  );
}
