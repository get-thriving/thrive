// Rendering a component the way the app does, for a test (ADR 0027).
//
// The component gets the Strata theme, the top level info of a standard user,
// the links of the other services (at `*.example`), and a data router, so that links, `useFetcher` and `useNavigation` work. The
// returned `user` drives it the way a person would:
//
//   const { user } = renderWithProviders(<ChoreCard chore={chore} />);
//   await user.click(screen.getByRole("button", { name: "Archive" }));
import { ThemeProvider } from "@mui/material";
import { type RenderResult, render } from "@testing-library/react";
import userEvent, { type UserEvent } from "@testing-library/user-event";
import type { ReactNode } from "react";
import { createRoutesStub, Outlet } from "react-router";

import { buildStrataTheme } from "#/core/infra/component/strata-theme";
import {
  type ServiceLinks,
  ServiceLinksContext,
} from "#/core/infra/service-links-context";
import {
  type TopLevelInfo,
  TopLevelInfoContext,
} from "#/core/infra/top-level-context";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

type StubRoute = Parameters<typeof createRoutesStub>[0][number];

export interface RenderOptions {
  // What `TopLevelInfoContext` gives, on top of `makeTopLevelInfo()`.
  topLevelInfo?: Partial<TopLevelInfo>;
  // The address the component is shown at, with a query if the page reads one.
  path?: string;
  // What the page's own loader gives (`useLoaderData`), for rendering a whole
  // route module. With one, the page shows once the loader is done, so look
  // for it with `findBy...`.
  loader?: StubRoute["loader"];
  // What a post to the page itself does - a form or fetcher with no action
  // of its own posts there.
  action?: StubRoute["action"];
  // Other routes the page can link, post or navigate to.
  routes?: StubRoute[];
  // What the app's root route loaded (`useRouteLoaderData("root")`): the
  // user's settings, such as their keys. Left out, there is no root route.
  rootData?: unknown;
}

export interface RenderWithProvidersResult extends RenderResult {
  user: UserEvent;
}

export const TEST_SERVICE_LINKS: ServiceLinks = {
  webApiProgressReporterUrl: "wss://webapi.example/progress-reporter",
  publishedUrl: "https://published.example/",
  docsUrl: "https://docs.example/",
};

export function Providers(props: {
  topLevelInfo?: Partial<TopLevelInfo>;
  children: ReactNode;
}) {
  return (
    <ThemeProvider theme={buildStrataTheme()}>
      <ServiceLinksContext.Provider value={TEST_SERVICE_LINKS}>
        <TopLevelInfoContext.Provider
          value={makeTopLevelInfo(props.topLevelInfo)}
        >
          {props.children}
        </TopLevelInfoContext.Provider>
      </ServiceLinksContext.Provider>
    </ThemeProvider>
  );
}

export function renderWithProviders(
  ui: ReactNode,
  options: RenderOptions = {},
): RenderWithProvidersResult {
  const path = options.path ?? "/";
  const pages: StubRoute[] = [
    {
      path: path.split("?")[0],
      loader: options.loader,
      action: options.action,
      Component: () => (
        <Providers topLevelInfo={options.topLevelInfo}>{ui}</Providers>
      ),
    },
    ...(options.routes ?? []),
  ];
  const Stub = createRoutesStub(
    options.rootData === undefined
      ? pages
      : [
          {
            id: "root",
            loader: () => options.rootData,
            Component: Outlet,
            children: pages,
          },
        ],
  );
  const user = userEvent.setup();
  return { user, ...render(<Stub initialEntries={[path]} />) };
}
