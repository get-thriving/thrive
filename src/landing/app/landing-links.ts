const {
  appUrl,
  docsUrl,
  communityUrl,
  sourceUrl,
  supportEmail,
  linkTermsUrl,
  linkPrivacyUrl,
  linkRefundsUrl,
} = __LANDING_LINKS__;

function download(distribution: string): string {
  return `${appUrl}/apps-latest-versions?distribution=${distribution}`;
}

/** Every place the page sends people to, so the pages hold no URLs of their own. */
export const landingLinks = {
  app: appUrl,
  signIn: `${appUrl}/app/workspace`,
  docs: docsUrl,
  community: communityUrl,
  source: sourceUrl,
  supportMailto: `mailto:${supportEmail}`,
  supportEmail,
  selfHostGuide: `${docsUrl}/how-tos/self-hosting/`,
  buySelfHostedLicense: `${appUrl}/app/public/store/self-hosted`,
  manageSelfHostedSubscription: `${appUrl}/app/public/store/self-hosted/manage`,
  // The merchant of record of what is sold (ADR 0024).
  linkTerms: linkTermsUrl,
  linkPrivacy: linkPrivacyUrl,
  linkRefunds: linkRefundsUrl,
  cli: `${docsUrl}/concepts/clients/`,
  downloadMac: download("mac-web"),
  downloadIos: download("app-store"),
  downloadAndroid: download("google-play-store"),
} as const;
