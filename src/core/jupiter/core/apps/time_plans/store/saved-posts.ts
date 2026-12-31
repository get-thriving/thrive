/**
 * Keeping up with what the panels of a time plan save on the pages of others.
 *
 * The inline editors in the activity panel (ADR 0029) post each row to the page
 * of the entity it is of, and React Router reloads the plan after. That reload
 * is slow, and closing the panel, or opening another one, drops it: the
 * navigation takes its place, and it has no reason of its own to load the plan
 * again. So what a post sends back goes in the store as soon as it is here, as
 * the edits of the view itself do (ADR 0013), and a reload that was dropped is
 * asked for again.
 *
 * React Router says that a post is back by asking the plan whether to reload.
 * Watching the fetchers instead would miss some: a panel closed right as a post
 * comes back takes its fetcher with it before React has drawn it.
 */
import { startTransition, useEffect, useRef, useState } from "react";
import {
  type ShouldRevalidateFunction,
  useFetchers,
  useLocation,
  useNavigation,
  useRevalidator,
} from "react-router";

import { useTimePlanStore } from "#/core/apps/time_plans/store/context";
import type {
  TimePlanEntityDelta,
  TimePlanEntityKind,
} from "#/core/apps/time_plans/store/store";
import type { ActionResult } from "#/core/infra/action-result";

// What the actions of the entities' pages call what they changed.
const UPDATED_ENTITIES: Record<string, TimePlanEntityKind> = {
  updated_time_plan_activity: "activities",
  updated_inbox_task: "inboxTasks",
  updated_big_plan: "bigPlans",
  updated_todo_task: "todoTasks",
  updated_habit: "habits",
  updated_habit_stack: "habitStacks",
  updated_chore: "chores",
  updated_chore_stack: "choreStacks",
};

// How long nothing must be going on before a dropped reload is asked for again.
// What was posted already shows, so there is no hurry, while a reload asked for
// just as the user goes somewhere would have them wait for it.
const RELOAD_AFTER_MS = 500;

type PostResult = ActionResult<object> | null | undefined;

/** The entities an action says it updated, for the store to take in. */
export function deltaFromPost(result: PostResult): TimePlanEntityDelta {
  if (result?.theType !== "no-error-some-data") {
    return {};
  }
  const delta: Record<string, unknown> = {};
  for (const [name, entity] of Object.entries(result.data)) {
    if (name in UPDATED_ENTITIES && entity) {
      delta[UPDATED_ENTITIES[name]] = [entity];
    }
  }
  return delta;
}

// The plans on screen, told of each post. Only a browser asks whether to
// reload, so this is never shared between users.
const listeners = new Set<(result: PostResult) => void>();

/** Has `useSavedPosts` hear of the posts that `inner` reloads the plan for. */
export function tellingSavedPosts(
  inner: ShouldRevalidateFunction,
): ShouldRevalidateFunction {
  return (args) => {
    const reload = inner(args);
    const result = args.actionResult as PostResult;
    if (
      reload &&
      args.formMethod !== undefined &&
      args.formMethod !== "GET" &&
      result?.theType !== "some-error-no-data"
    ) {
      listeners.forEach((listener) => listener(result));
    }
    return reload;
  };
}

/**
 * Merges what is posted while the plan is open into its store, and reloads the
 * plan if the reload after a post was dropped. `loaderData` is what the plan's
 * loader gave: a new one means that it ran again.
 */
export function useSavedPosts(loaderData: unknown): void {
  const { resolveMutation } = useTimePlanStore();
  const fetchers = useFetchers();
  const navigation = useNavigation();
  const revalidator = useRevalidator();
  const location = useLocation();

  const latestLoaderData = useRef(loaderData);
  useEffect(() => {
    latestLoaderData.current = loaderData;
  }, [loaderData]);

  // The loader data from before the last post, which is out of date for as long
  // as it is what is on screen.
  const [outOfDate, setOutOfDate] = useState<{ loaderData: unknown } | null>(
    null,
  );

  useEffect(() => {
    function listener(result: PostResult) {
      // Nothing was applied ahead of a post, so there is no mutation to end.
      resolveMutation("", deltaFromPost(result), "plan");
      // React Router says in a transition that it is loading. So does this, to
      // be drawn with it: before, nothing would seem to be going on.
      startTransition(() =>
        setOutOfDate({ loaderData: latestLoaderData.current }),
      );
    }
    listeners.add(listener);
    return () => {
      listeners.delete(listener);
    };
  }, [resolveMutation]);

  const reloadDropped =
    outOfDate !== null &&
    outOfDate.loaderData === loaderData &&
    navigation.state === "idle" &&
    revalidator.state === "idle" &&
    fetchers.every((fetcher) => fetcher.state === "idle");
  const { revalidate } = revalidator;
  // Going somewhere else drops this reload too, so each place asks again.
  useEffect(() => {
    if (!reloadDropped) {
      return;
    }
    const timer = setTimeout(() => void revalidate(), RELOAD_AFTER_MS);
    return () => clearTimeout(timer);
  }, [reloadDropped, location.key, revalidate]);
}
