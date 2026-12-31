import { screen, waitFor } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { useExpandedRail } from "#/core/infra/component/use-expanded-rail";
import { renderWithProviders } from "#/core/testing/render";

function Rail() {
  const [expanded, toggle] = useExpandedRail();
  return <button onClick={toggle}>{expanded ? "labels" : "icons"}</button>;
}

describe("useExpandedRail", () => {
  it("answers at once, and saves the setting", async () => {
    const saved: FormData[] = [];
    const { user } = renderWithProviders(<Rail />, {
      path: "/app/workspace",
      rootData: { useExpandedRail: false },
      routes: [
        {
          path: "/app/workspace/account",
          action: async ({ request }) => {
            saved.push(await request.formData());
            return null;
          },
        },
      ],
    });

    await user.click(await screen.findByRole("button", { name: "icons" }));

    expect(screen.getByRole("button", { name: "labels" })).toBeTruthy();
    await waitFor(() => expect(saved).toHaveLength(1));
    expect(Object.fromEntries(saved[0])).toEqual({
      intent: "set-expanded-rail",
      useExpandedRail: "true",
    });
  });
});
