import type { Note } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  PUBLISHED_DESCRIPTION_MAX_CHARS,
  buildPublishedPageMeta,
  createPublishedMetaFunction,
  metaDescriptorsForPublishedPage,
  publishedCanonicalUrl,
  publishedDirListingSummary,
  publishedMetaRobots,
  publishedMetaTitle,
  publishedSummaryFromNote,
} from "~/rendering/published-meta";

const URL_OF_PAGE = new URL(
  "https://example.org/publish/metric/ext?date=2026-06-15#top",
);

function aNote(text: string): Note {
  return {
    content: [{ kind: "paragraph", correlation_id: "1", text }],
  } as unknown as Note;
}

function aMeta(
  overrides: Partial<Parameters<typeof buildPublishedPageMeta>[0]> = {},
) {
  return buildPublishedPageMeta({
    url: URL_OF_PAGE,
    entityType: "Metric",
    name: "Weight",
    ...overrides,
  });
}

describe("the meta of a published page", () => {
  it("names the page without its query or its fragment", () => {
    expect(publishedCanonicalUrl(URL_OF_PAGE)).toBe(
      "https://example.org/publish/metric/ext",
    );
  });

  it("sums up a note by its first words", () => {
    expect(publishedSummaryFromNote(aNote("Kept  daily"))).toBe("Kept daily");
    expect(publishedSummaryFromNote(null)).toBeUndefined();
  });

  it.each([
    [{ subdirs: [1, 2], entries: [1] }, "2 folder(s), 1 doc(s)"],
    [{ subdirs: [], entries: [1] }, "1 doc(s)"],
    [{ subdirs: [1], entries: [] }, "1 folder(s)"],
    [{ subdirs: [], entries: [] }, "Shared folder on Thrive"],
  ])("sums up a folder by what is in it", (dirLoad, summary) => {
    expect(publishedDirListingSummary(dirLoad)).toBe(summary);
  });

  describe("built for a page", () => {
    it("is an unlisted article by default", () => {
      expect(aMeta()).toEqual({
        name: "Weight",
        entityType: "Metric",
        summary: "Shared Metric on Thrive",
        dateModified: null,
        canonicalUrl: "https://example.org/publish/metric/ext",
        ogType: "article",
        indexable: false,
      });
    });

    it("is summed up by what it was given, or else by its note", () => {
      expect(aMeta({ summary: "3 entries", note: aNote("x") }).summary).toBe(
        "3 entries",
      );
      expect(aMeta({ note: aNote("From the note") }).summary).toBe(
        "From the note",
      );
      expect(aMeta({ note: null }).summary).toBe("Shared Metric on Thrive");
    });

    it("cuts a long summary short", () => {
      const summary = aMeta({ summary: `  ${"word ".repeat(60)}` }).summary;

      expect(summary).toHaveLength(PUBLISHED_DESCRIPTION_MAX_CHARS);
      expect(summary.endsWith("word…")).toBe(true);
    });
  });

  it("is titled by the name, the kind of thing and the site", () => {
    expect(publishedMetaTitle(aMeta())).toBe("Weight · Metric · Thrive");
  });

  it("asks robots not to index a page that is only unlisted", () => {
    expect(publishedMetaRobots(aMeta())).toBe("noindex,nofollow");
    expect(publishedMetaRobots(aMeta({ indexable: true }))).toBe(
      "index,follow",
    );
  });

  describe("as tags", () => {
    it("say a page that was not loaded is not found", () => {
      expect(metaDescriptorsForPublishedPage(undefined)).toEqual([
        { title: "Not found · Thrive" },
      ]);
    });

    it("describe the page to search engines and to whatever unfurls a link", () => {
      const tags = metaDescriptorsForPublishedPage(
        aMeta({ dateModified: "2026-06-15T09:00:00Z", ogType: "website" }),
      );

      expect(tags).toEqual(
        expect.arrayContaining([
          { title: "Weight · Metric · Thrive" },
          { name: "robots", content: "noindex,nofollow" },
          {
            tagName: "link",
            rel: "canonical",
            href: "https://example.org/publish/metric/ext",
          },
          { property: "og:type", content: "website" },
          { name: "twitter:description", content: "Shared Metric on Thrive" },
          {
            "script:ld+json": {
              "@context": "https://schema.org",
              "@type": "CreativeWork",
              name: "Weight",
              description: "Shared Metric on Thrive",
              url: "https://example.org/publish/metric/ext",
              dateModified: "2026-06-15T09:00:00Z",
            },
          },
        ]),
      );
    });

    it("leave out when it changed if that is not known", () => {
      const tags = metaDescriptorsForPublishedPage(aMeta());
      const jsonLd = tags.find((tag) => "script:ld+json" in tag) as {
        "script:ld+json": object;
      };

      expect(jsonLd["script:ld+json"]).not.toHaveProperty("dateModified");
    });

    it("come from what the loader gave", () => {
      const meta = createPublishedMetaFunction();
      const pageMeta = aMeta();

      expect(meta({ loaderData: { pageMeta } } as never)).toEqual(
        metaDescriptorsForPublishedPage(pageMeta),
      );
      expect(meta({ loaderData: undefined } as never)).toEqual([
        { title: "Not found · Thrive" },
      ]);
    });
  });
});
