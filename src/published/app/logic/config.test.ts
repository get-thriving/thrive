import { AppCore } from "@jupiter/webapi-client";
import { useContext } from "react";
import { renderHook } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ServicePropertiesContext } from "~/logic/config";

describe("the published site's service properties in the browser", () => {
  it("are those of the published site, with no maps key, outside a provider", () => {
    const { result } = renderHook(() => useContext(ServicePropertiesContext));

    expect(result.current).toMatchObject({
      appCore: AppCore.PUBLISHED,
      googleMapsApiKey: null,
    });
  });
});
