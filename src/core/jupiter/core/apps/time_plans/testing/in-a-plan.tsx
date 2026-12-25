// The store a time plan's page keeps for the panels under it, for a test that
// renders one of those panels (ADR 0027):
//
//   renderRoute(page, { path, loaderData, wrapper: inAPlan() });
import { SnackbarProvider } from "notistack";
import type { ReactNode } from "react";

import { TimePlanStoreProvider } from "#/core/apps/time_plans/store/context";
import type { TimePlanEntitySnapshot } from "#/core/apps/time_plans/store/store";

export function inAPlan(snapshot: TimePlanEntitySnapshot = {}) {
  return function InAPlan(props: { children: ReactNode }) {
    return (
      <SnackbarProvider>
        <TimePlanStoreProvider sources={{ plan: snapshot }}>
          {props.children}
        </TimePlanStoreProvider>
      </SnackbarProvider>
    );
  };
}
