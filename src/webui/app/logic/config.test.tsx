import { AppCore } from "@jupiter/webapi-client";
import type { ReactNode } from "react";
import { renderHook } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import type { ServicePropertiesClient } from "~/logic/config";
import { ServicePropertiesContext, useServiceProperties } from "~/logic/config";

describe("the WebUI's service properties in the browser", () => {
  it("are those of the WebUI, with no native sign in, outside a provider", () => {
    const { result } = renderHook(() => useServiceProperties());

    expect(result.current).toMatchObject({
      appCore: AppCore.WEBUI,
      googleMapsApiKey: null,
      nativeSignIn: { googleWebClientId: "", googleIosClientId: "" },
    });
  });

  it("are what the provider gives", () => {
    const given = {
      docsUrl: "https://docs.example.org",
    } as ServicePropertiesClient;
    const wrapper = ({ children }: { children: ReactNode }) => (
      <ServicePropertiesContext.Provider value={given}>
        {children}
      </ServicePropertiesContext.Provider>
    );

    expect(
      renderHook(() => useServiceProperties(), { wrapper }).result.current,
    ).toBe(given);
  });
});
