import { describe, expect, it } from "vitest";

import { landingLinks } from "~/landing-links";

describe("the landing page's links", () => {
  it("send people into the app to sign in and to buy", () => {
    expect(landingLinks.signIn).toBe("https://app.example.com/app/workspace");
    expect(landingLinks.buySelfHostedLicense).toBe(
      "https://app.example.com/app/public/store/self-hosted",
    );
    expect(landingLinks.manageSelfHostedSubscription).toBe(
      "https://app.example.com/app/public/store/self-hosted/manage",
    );
  });

  it("download each app through the WebUI, which knows the latest one", () => {
    expect(landingLinks.downloadMac).toBe(
      "https://app.example.com/apps-latest-versions?distribution=mac-web",
    );
    expect(landingLinks.downloadIos).toMatch(/distribution=app-store$/u);
    expect(landingLinks.downloadAndroid).toMatch(
      /distribution=google-play-store$/u,
    );
  });

  it("point into the docs", () => {
    expect(landingLinks.selfHostGuide).toBe(
      "https://docs.example.com/how-tos/self-hosting/",
    );
    expect(landingLinks.cli).toBe("https://docs.example.com/concepts/clients/");
  });

  it("mail support", () => {
    expect(landingLinks.supportMailto).toBe("mailto:support@example.com");
  });

  it("are all absolute", () => {
    for (const [name, link] of Object.entries(landingLinks)) {
      expect(link, name).toMatch(/^(https:\/\/|mailto:)|@/u);
    }
  });
});
