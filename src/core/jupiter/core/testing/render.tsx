// Rendering a component the way the app does, for a test (ADR 0027).
//
// The component gets the Strata theme, the top level info of a standard user,
// the links of the other services (at `*.example`), and a data router, so that links, `useFetcher` and `useNavigation` work. The
// returned `user` drives it the way a person would:
//
//   const { user } = renderWithProviders(<ChoreCard chore={chore} />);
//   await user.click(screen.getByRole("button", { name: "Archive" }));
//
// `renderRoute` shows a whole route module the same way, in the app's
// columns, so its header and the controls it is handed draw too.
import { ThemeProvider } from "@mui/material";
import { type RenderResult, render } from "@testing-library/react";
import userEvent, { type UserEvent } from "@testing-library/user-event";
import { type ComponentType, Fragment, type ReactNode } from "react";
import {
  createRoutesStub,
  Outlet,
  useLocation,
  useNavigation,
} from "react-router";

import { StrataColumnsProvider } from "#/core/infra/component/layout/strata-columns-provider";
import { buildStrataTheme } from "#/core/infra/component/strata-theme";
import {
  type ServiceLinks,
  ServiceLinksContext,
} from "#/core/infra/service-links-context";
import {
  type TopLevelInfo,
  TopLevelInfoContext,
} from "#/core/infra/top-level-context";
import { OnAPhone } from "#/core/testing/on-a-phone";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

type StubRoute = Parameters<typeof createRoutesStub>[0][number];

export interface RenderOptions {
  // What `TopLevelInfoContext` gives, on top of `makeTopLevelInfo()`.
  topLevelInfo?: Partial<TopLevelInfo>;
  // The address the component is shown at, with a query if the page reads one.
  path?: string;
  // The route's own path, with its params (`/time-plans/:id`), for a page that
  // reads them. Left out, the address without its query.
  pattern?: string;
  // What the page's own loader gives (`useLoaderData`), for rendering a whole
  // route module. With one, the page shows once the loader is done, so look
  // for it with `findBy...`.
  loader?: StubRoute["loader"];
  // What a post to the page itself does - a form or fetcher with no action
  // of its own posts there.
  action?: StubRoute["action"];
  // Other routes the page can link, post or navigate to.
  routes?: StubRoute[];
  // Routes under the page, shown in its outlet, whose loader data the page
  // can read (`useMatches`).
  children?: StubRoute[];
  // The route module's `handle`, for rendering a whole route module in the
  // app's columns, as it is shown: the page's header then draws, and with it
  // the controls its first card hands it (its buttons and filters).
  handle?: unknown;
  // What the routes above the page give it, as a provider of a context of
  // theirs: a time plan's store, say.
  wrapper?: ComponentType<{ children: ReactNode }>;
  // What the app's root route loaded (`useRouteLoaderData("root")`): the
  // user's settings, such as their keys. Left out, there is no root route.
  rootData?: unknown;
  // What a route above the page loaded (`useRouteLoaderData(id)`), as a
  // panel reads the page it opens from. The wrapper is then that route's,
  // around the page and the routes next to it, so what it holds outlives
  // going from one to the other.
  parentData?: { id: string; loaderData: unknown };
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
  return renderPage(() => ui, options);
}

/** A route module: its page, and what else React Router takes from it. */
export interface RouteModule {
  default: ComponentType;
  handle?: unknown;
  ErrorBoundary?: ComponentType;
}

export interface RenderRouteOptions extends Omit<RenderOptions, "handle"> {
  // What the page's loader gives. Left out with `loader` left out too, the
  // page has no loader.
  loaderData?: unknown;
  // Shown on a phone, where `useBigScreen` is false.
  phone?: boolean;
}

/**
 * Renders a whole route module as the app shows it, in its column, with what
 * its loader gives and its error boundary for when the loader throws:
 *
 *   renderRoute(page, { path: PATH, pattern: "/plans/:id", loaderData });
 *   expect(await screen.findByText("This week")).toBeTruthy();
 */
export function renderRoute(
  module: RouteModule,
  options: RenderRouteOptions = {},
): RenderWithProvidersResult {
  const Page = module.default;
  return renderPage(() => <Page />, {
    ...options,
    loader:
      options.loader ??
      ("loaderData" in options ? () => options.loaderData : undefined),
    handle: module.handle ?? {},
    errorBoundary: module.ErrorBoundary,
  });
}

// Puts where the page is, and whether React Router is moving, in the
// document, for routeState to read.
function RouteProbe() {
  const location = useLocation();
  const navigation = useNavigation();
  return (
    <span
      hidden
      data-route-probe=""
      data-pathname={location.pathname}
      data-search={location.search}
      data-navigation={navigation.state}
    />
  );
}

export interface RouteState {
  pathname: string;
  search: string;
  /** "idle", or "loading" or "submitting" while React Router moves. */
  navigation: string;
}

/**
 * Where the page that renderWithProviders or renderRoute shows is, and
 * whether React Router is moving: a page that writes to its own query is
 * busy until the move is done.
 */
export function routeState(): RouteState {
  const probe = document.querySelector("[data-route-probe]");
  return {
    pathname: probe?.getAttribute("data-pathname") ?? "",
    search: probe?.getAttribute("data-search") ?? "",
    navigation: probe?.getAttribute("data-navigation") ?? "",
  };
}

function renderPage(
  content: () => ReactNode,
  options: RenderOptions & {
    errorBoundary?: ComponentType;
    phone?: boolean;
  },
): RenderWithProvidersResult {
  const path = options.path ?? "/";
  const parentData = options.parentData;
  const ParentWrapper = options.wrapper ?? Fragment;
  const Wrapper =
    parentData === undefined ? (options.wrapper ?? Fragment) : Fragment;
  function Frame(props: { children: ReactNode }) {
    const wrapped = <Wrapper>{props.children}</Wrapper>;
    const inColumns =
      options.handle === undefined ? (
        wrapped
      ) : (
        <StrataColumnsProvider offsetLeft={0} phone={options.phone ?? false}>
          {wrapped}
        </StrataColumnsProvider>
      );
    return (
      <Providers topLevelInfo={options.topLevelInfo}>
        {options.phone ? <OnAPhone>{inColumns}</OnAPhone> : inColumns}
      </Providers>
    );
  }
  const ErrorBoundary = options.errorBoundary;
  const pages: StubRoute[] = [
    {
      id: "page",
      path: options.pattern ?? path.split("?")[0],
      loader: options.loader,
      action: options.action,
      handle: options.handle,
      children: options.children,
      Component: () => (
        <Frame>
          <RouteProbe />
          {content()}
        </Frame>
      ),
      ErrorBoundary:
        ErrorBoundary === undefined
          ? undefined
          : () => (
              <Frame>
                <ErrorBoundary />
              </Frame>
            ),
    },
    ...(options.routes ?? []),
  ];
  const underParent: StubRoute[] =
    parentData === undefined
      ? pages
      : [
          {
            id: parentData.id,
            loader: () => parentData.loaderData,
            Component: () => (
              <ParentWrapper>
                <Outlet />
              </ParentWrapper>
            ),
            children: pages,
          },
        ];
  const Stub = createRoutesStub(
    options.rootData === undefined
      ? underParent
      : [
          {
            id: "root",
            loader: () => options.rootData,
            Component: Outlet,
            children: underParent,
          },
        ],
  );
  const user = userEvent.setup();
  return { user, ...render(<Stub initialEntries={[path]} />) };
}
