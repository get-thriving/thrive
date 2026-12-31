import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { Location } from "@jupiter/webapi-client";

import { useLocationSearchInstant } from "#/core/common/sub/locations/component/location-search-instant";
import { noErrorSomeData } from "#/core/infra/action-result";
import { renderWithProviders } from "#/core/testing/render";

function Search(props: {
  query: string;
  enabled?: boolean;
  candidates?: boolean;
}) {
  const { searchResult, searching } = useLocationSearchInstant(
    props.query,
    props.enabled ?? true,
    { includeCandidates: props.candidates ?? true },
  );
  return (
    <>
      <p>{searching ? "searching" : "idle"}</p>
      <p>
        found{" "}
        {searchResult
          ? searchResult.locations.map((location) => location.name).join(", ")
          : "nothing"}
      </p>
    </>
  );
}

function searchRoute(seen: string[]) {
  return {
    path: "/app/workspace/core/locations/search-instant",
    loader: ({ request }: { request: Request }) => {
      const url = new URL(request.url);
      seen.push(url.search);
      return noErrorSomeData({
        query: url.searchParams.get("query") ?? "",
        result: {
          locations: [{ name: "Home" } as Location],
          candidates: [],
        },
      });
    },
  };
}

describe("useLocationSearchInstant", () => {
  it("looks up the trimmed query, after a pause, and gives back what it found", async () => {
    const seen: string[] = [];
    renderWithProviders(<Search query="  hom " candidates={false} />, {
      routes: [searchRoute(seen)],
    });

    expect(await screen.findByText("found Home")).toBeTruthy();
    expect(seen).toEqual(["?query=hom&includeCandidates=false"]);
    expect(screen.getByText("idle")).toBeTruthy();
  });

  it("looks up nothing for an empty query, or while it is off", async () => {
    const seen: string[] = [];
    renderWithProviders(
      <>
        <Search query="   " />
        <Search query="home" enabled={false} />
      </>,
      { routes: [searchRoute(seen)] },
    );

    await new Promise((resolve) => setTimeout(resolve, 400));
    expect(seen).toEqual([]);
    expect(screen.getAllByText("found nothing")).toHaveLength(2);
  });
});
