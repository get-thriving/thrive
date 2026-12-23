import { renderHook } from "@testing-library/react";
import { useContext } from "react";
import { describe, expect, it } from "vitest";

import { ServiceLinksContext } from "#/core/infra/service-links-context";

describe("ServiceLinksContext", () => {
  it("links nowhere real until the service says where", () => {
    const { result } = renderHook(() => useContext(ServiceLinksContext));

    expect(Object.keys(result.current).sort()).toEqual([
      "docsUrl",
      "publishedUrl",
      "webApiProgressReporterUrl",
    ]);
  });
});
