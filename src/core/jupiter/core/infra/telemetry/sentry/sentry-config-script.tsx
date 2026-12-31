import type { SentryConfig } from "#/core/infra/telemetry/sentry/sentry-shared";

/** The id of the element that carries the config to the browser. */
export const SENTRY_CONFIG_ELEMENT_ID = "sentry-config";

/**
 * Hands the browser what it needs to report to Sentry, in the document so that
 * it is there before the app's code runs and the first error is not lost to
 * waiting for data. Renders nothing where there is no config.
 */
export function SentryConfigScript({
  config,
}: {
  config: SentryConfig | undefined;
}) {
  if (config === undefined) {
    return null;
  }

  return (
    <script
      id={SENTRY_CONFIG_ELEMENT_ID}
      type="application/json"
      // `<` is escaped so that nothing in a value can close the tag.
      dangerouslySetInnerHTML={{
        __html: JSON.stringify(config).replace(/</g, "\\u003c"),
      }}
    />
  );
}
