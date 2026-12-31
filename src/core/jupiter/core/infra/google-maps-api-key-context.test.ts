import { renderHook } from "@testing-library/react";
import { useContext } from "react";
import { describe, expect, it } from "vitest";

import { GoogleMapsApiKeyContext } from "#/core/infra/google-maps-api-key-context";

describe("GoogleMapsApiKeyContext", () => {
  it("has no key until the service gives one", () => {
    const { result } = renderHook(() => useContext(GoogleMapsApiKeyContext));

    expect(result.current).toEqual({ googleMapsApiKey: null });
  });
});
