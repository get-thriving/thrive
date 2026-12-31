// What every published page is checked for (ADR 0027): it shows what was
// shared, names it in the page head, and says so when it cannot be loaded.
import { screen, waitFor } from "@testing-library/react";
import { expect, it } from "vitest";
import type { RouteModule } from "@jupiter/core/testing/render";
import { renderRoute } from "@jupiter/core/testing/render";
import { itExplainsLoadErrors } from "@jupiter/core/testing/route-page";

import { buildPublishedPageMeta } from "~/rendering/published-meta";

interface PublishedPageCase {
  /** The page's address, and the route pattern it matches. */
  path: string;
  pattern: string;
  /** The kind of entity, as the page head names it. */
  entityType: string;
  /** What the loader gives the page, the page head aside. */
  loaderData: Record<string, unknown>;
  /** A text, or the value of a box, the page shows when it shows what was shared. */
  shows: string;
  /** What the page says when nothing is shared there, or loading fails. */
  notFound: string;
  error: string;
}

/** Renders the page with what the loader gives it, the page head included. */
export function renderPublishedPage(
  page: RouteModule,
  { path, pattern, entityType, loaderData, shows }: PublishedPageCase,
) {
  return renderRoute(page, {
    path,
    pattern,
    loaderData: {
      pageMeta: buildPublishedPageMeta({
        url: new URL(`https://published.test${path}`),
        entityType,
        name: shows,
      }),
      ...loaderData,
    },
  });
}

/** The checks every published page passes. */
export function itIsAPublishedPage(
  page: RouteModule & { meta?: (args: never) => unknown },
  pageCase: PublishedPageCase,
) {
  it("shows what was shared", async () => {
    renderPublishedPage(page, pageCase);

    await waitFor(() =>
      expect(
        screen.queryAllByText(pageCase.shows, { exact: false }).length +
          screen.queryAllByDisplayValue(pageCase.shows).length,
      ).toBeGreaterThan(0),
    );
  });

  it("names what was shared in the page head", () => {
    const pageMeta = buildPublishedPageMeta({
      url: new URL(`https://published.test${pageCase.path}`),
      entityType: pageCase.entityType,
      name: pageCase.shows,
    });

    expect(page.meta?.({ loaderData: { pageMeta } } as never)).toContainEqual({
      title: expect.stringContaining(pageCase.shows),
    });
  });

  itExplainsLoadErrors(page, {
    path: pageCase.path,
    pattern: pageCase.pattern,
    notFound: pageCase.notFound,
    error: pageCase.error,
  });
}
