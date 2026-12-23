import { AppDistribution, AppPlatform, AppShell } from "@jupiter/webapi-client";
import { ThemeProvider } from "@mui/material";
import { render, screen } from "@testing-library/react";
import type { ReactNode } from "react";
import { createMemoryRouter, Outlet, RouterProvider } from "react-router";
import { describe, expect, it } from "vitest";

import { useOpenDefaultBranch } from "#/core/infra/component/layout/use-open-default-branch";
import { buildStrataTheme } from "#/core/infra/component/strata-theme";
import { FrontDoorInfoContext } from "#/core/infra/frontdoor-info-context";

function List({ to }: { to: string | undefined }) {
  useOpenDefaultBranch(to);
  return (
    <>
      <p>list</p>
      <Outlet />
    </>
  );
}

function Entry() {
  return <p>entry</p>;
}

function on(appPlatform: AppPlatform, to: string | undefined, at: string) {
  const router = createMemoryRouter(
    [
      {
        path: "/journals",
        Component: () => <List to={to} />,
        children: [{ path: ":id", Component: Entry }],
      },
    ],
    { initialEntries: [at] },
  );
  const Wrapper = ({ children }: { children: ReactNode }) => (
    <ThemeProvider theme={buildStrataTheme()}>
      <FrontDoorInfoContext.Provider
        value={{
          clientVersion: "1",
          appShell: AppShell.BROWSER,
          appPlatform,
          appDistribution: AppDistribution.WEB,
        }}
      >
        {children}
      </FrontDoorInfoContext.Provider>
    </ThemeProvider>
  );
  render(
    <Wrapper>
      <RouterProvider router={router} />
    </Wrapper>,
  );
  return router;
}

describe("useOpenDefaultBranch", () => {
  it("goes on to the entry, keeping the list's filters", async () => {
    const router = on(AppPlatform.TABLET_IOS, "/journals/7", "/journals?q=1");

    expect(await screen.findByText("entry")).toBeTruthy();
    expect(router.state.location.pathname).toBe("/journals/7");
    expect(router.state.location.search).toBe("?q=1");
    expect(router.state.historyAction).toBe("REPLACE");
  });

  it("leaves the list alone on a phone, or with nothing to open", async () => {
    const phone = on(AppPlatform.MOBILE_IOS, "/journals/7", "/journals");
    expect(await screen.findByText("list")).toBeTruthy();
    expect(phone.state.location.pathname).toBe("/journals");
  });

  it("leaves an entry that is open where it is", async () => {
    const router = on(AppPlatform.TABLET_IOS, "/journals/7", "/journals/3");

    expect(await screen.findByText("entry")).toBeTruthy();
    expect(router.state.location.pathname).toBe("/journals/3");
  });

  it("does nothing when there is no entry", async () => {
    const router = on(AppPlatform.TABLET_IOS, undefined, "/journals");

    expect(await screen.findByText("list")).toBeTruthy();
    expect(router.state.location.pathname).toBe("/journals");
  });
});
