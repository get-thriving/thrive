import type { GpsCoordinates } from "@jupiter/webapi-client";

import { aFieldError, type SomeErrorNoData } from "#/core/infra/action-result";

/** What a form's latitude and longitude give: GPS coordinates, none, or why not. */
export type GpsFromForm =
  | { kind: "gps"; gps: GpsCoordinates | null }
  | { kind: "error"; error: SomeErrorNoData };

function emptyToNull(value: string | undefined): string | null {
  const trimmed = value?.trim() ?? "";
  return trimmed === "" ? null : trimmed;
}

function coordinate(
  value: string | null,
  field: "latitude" | "longitude",
): number | SomeErrorNoData {
  if (value === null) {
    return aFieldError(
      `/gps/${field}`,
      `Give the ${field} too, or clear the ${field === "latitude" ? "longitude" : "latitude"}`,
    );
  }
  const asNumber = Number(value);
  if (!Number.isFinite(asNumber)) {
    return aFieldError(`/gps/${field}`, `The ${field} is a number`);
  }
  return asNumber;
}

/**
 * The GPS coordinates of a location's form. Both empty is a location without
 * them. One of them alone, or one that is not a number, is an error on that
 * field, rather than coordinates the WebAPI is sent as `NaN` (which JSON has
 * no word for). The WebAPI checks that they are on the globe.
 */
export function gpsFromForm(
  latitude: string | undefined,
  longitude: string | undefined,
): GpsFromForm {
  const lat = emptyToNull(latitude);
  const lng = emptyToNull(longitude);
  if (lat === null && lng === null) {
    return { kind: "gps", gps: null };
  }

  const theLatitude = coordinate(lat, "latitude");
  if (typeof theLatitude !== "number") {
    return { kind: "error", error: theLatitude };
  }
  const theLongitude = coordinate(lng, "longitude");
  if (typeof theLongitude !== "number") {
    return { kind: "error", error: theLongitude };
  }
  return {
    kind: "gps",
    gps: { latitude: theLatitude, longitude: theLongitude },
  };
}
