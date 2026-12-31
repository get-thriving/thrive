import { defineConfig } from "vitest/config";

// The unit tests of the mobile app (ADR 0027), on a browser-like page as the
// WebView is, with Capacitor's plugins mocked and the settings of a build.
export default defineConfig({
  define: {
    __SHELL_CONFIG__: JSON.stringify({
      clientVersion: "1.2.3",
      hostedGlobalWebUiUrl: "https://app.example.org",
      frontDoorPattern:
        "/frontdoor?clientVersion=to-fill&appShell=mobile-capacitor&appPlatform=to-fill&appDistribution=to-fill&shellFeatures=local-picker,external-browser,native-sign-in,push-notifications",
      hasFirebase: true,
      telemetry: {
        dsn: "https://key@sentry.example.org/1",
        environment: "production",
      },
      allowHttp: false,
      loadTimeoutMs: 10_000,
    }),
  },
  test: {
    environment: "happy-dom",
    include: ["src/**/*.test.js"],
    restoreMocks: true,
  },
});
