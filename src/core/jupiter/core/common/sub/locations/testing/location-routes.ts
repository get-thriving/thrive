// The routes the location editors talk to, for a test (ADR 0027): a search
// that knows Home, the Gym and a park off the map, and saves that are held
// until the test lets them go.
import {
  JupiterLocationResolver,
  type Location,
  type LocationResolverCandidate,
} from "@jupiter/webapi-client";
import { act } from "@testing-library/react";

import { noErrorSomeData } from "#/core/infra/action-result";

export const HOME = {
  ref_id: "1",
  name: "Home",
  address_line: "1 Main St",
} as Location;
export const GYM = { ref_id: "2", name: "Gym" } as Location;
export const PARK = {
  name: "Central Park",
  address_line: "5th Ave",
  source: JupiterLocationResolver.GOOGLE_MAPS,
  source_id: "g-park",
} as LocationResolverCandidate;
export const PARK_LOCATION = { ref_id: "7", name: "Central Park" } as Location;

export function locationRoutes() {
  const saves: Array<{ owner: string; locations: string }> = [];
  const fromCandidate: Array<{ path: string; form: Record<string, string> }> =
    [];
  const pending: Array<() => void> = [];
  return {
    saves,
    fromCandidate,
    release: () => act(() => pending.shift()!()),
    routes: [
      {
        path: "/app/workspace/core/locations/search-instant",
        loader: ({ request }: { request: Request }) => {
          const query = new URL(request.url).searchParams.get("query") ?? "";
          return noErrorSomeData({
            query,
            result: {
              locations: [HOME, GYM].filter((location) =>
                location.name.toLowerCase().includes(query.toLowerCase()),
              ),
              candidates: [PARK],
            },
          });
        },
      },
      {
        path: "/app/workspace/core/locations/upsert-locations",
        action: async ({ request }: { request: Request }) => {
          const form = await request.formData();
          saves.push({
            owner: form.get("owner") as string,
            locations: form.get("locations") as string,
          });
          await new Promise<void>((resolve) => pending.push(resolve));
          return { theType: "no-error-no-data" };
        },
      },
      ...["upsert-from-candidate", "create-from-candidate"].map((name) => ({
        path: `/app/workspace/core/locations/${name}`,
        action: async ({ request }: { request: Request }) => {
          const form = await request.formData();
          fromCandidate.push({
            path: name,
            form: Object.fromEntries(
              [...form.entries()].map(([key, value]) => [key, String(value)]),
            ),
          });
          return noErrorSomeData({ location: PARK_LOCATION });
        },
      })),
    ],
  };
}
