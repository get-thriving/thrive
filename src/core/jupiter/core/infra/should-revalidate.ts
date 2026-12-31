import type { ShouldRevalidateFunction } from "react-router";

import { ignoringSectionFilterChanges } from "#/core/infra/section-filters";

// Section filters are only ever applied on the client, to data which is
// loaded whole, so both of these look past them.
export const basicShouldRevalidate: ShouldRevalidateFunction =
  ignoringSectionFilterChanges(
    ({
      currentUrl,
      defaultShouldRevalidate,
      formAction,
      formMethod,
      nextUrl,
    }) => {
      if (
        formAction === "/app/workspace/core/inbox-tasks/update-status-and-eisen"
      ) {
        return false;
      }

      if (formAction === "/app/workspace/core/notes/update") {
        return false;
      }

      if (
        currentUrl.pathname === nextUrl.pathname &&
        onlyDifferenceIsInTimeEventParamsSource(
          formMethod || "GET",
          currentUrl,
          nextUrl,
        )
      ) {
        return false;
      }

      return defaultShouldRevalidate;
    },
  );

export const standardShouldRevalidate: ShouldRevalidateFunction =
  ignoringSectionFilterChanges(
    ({
      currentUrl,
      defaultShouldRevalidate,
      formAction,
      formMethod,
      nextUrl,
    }) => {
      if (
        formAction === "/app/workspace/core/inbox-tasks/update-status-and-eisen"
      ) {
        return false;
      }

      if (formAction === "/app/workspace/apps/docs/update-action") {
        return false;
      }

      if (formAction === "/app/workspace/core/notes/update") {
        return false;
      }

      if (
        currentUrl.pathname === nextUrl.pathname &&
        onlyDifferenceIsInTimeEventParamsSource(
          formMethod || "GET",
          currentUrl,
          nextUrl,
        )
      ) {
        return false;
      }

      return defaultShouldRevalidate;
    },
  );

function onlyDifferenceIsInTimeEventParamsSource(
  formMethod: string,
  currentUrl: URL,
  nextUrl: URL,
): boolean {
  if (formMethod !== "GET") {
    return false;
  }

  const currentKeys = Array.from(currentUrl.searchParams.keys());
  const nextKeys = Array.from(nextUrl.searchParams.keys());

  if (currentKeys.length === 0 && nextKeys.length === 0) {
    return false;
  }

  for (const key of currentKeys) {
    if (
      key === "sourceStartDate" ||
      key === "sourceStartTimeInDay" ||
      key === "sourceDurationMins"
    ) {
      continue;
    }

    if (currentUrl.searchParams.get(key) !== nextUrl.searchParams.get(key)) {
      return false;
    }
  }

  for (const key of nextKeys) {
    if (
      key === "sourceStartDate" ||
      key === "sourceStartTimeInDay" ||
      key === "sourceDurationMins"
    ) {
      continue;
    }

    if (currentUrl.searchParams.get(key) !== nextUrl.searchParams.get(key)) {
      return false;
    }
  }

  return true;
}

/**
 * Whether a post is a row of an inline editor (ADR 0029) saved on the page
 * at `path`, which shows what it saved and need not load again. A row of a
 * page under it, such as a milestone's under its big plan, is not: the page
 * above lists what it changed.
 */
export function isRowSavedOn(
  args: Parameters<ShouldRevalidateFunction>[0],
  path: string,
): boolean {
  return args.formData?.get("intent") === "row" && args.formAction === path;
}
