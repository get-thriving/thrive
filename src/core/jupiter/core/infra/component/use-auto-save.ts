import {
  startTransition,
  useCallback,
  useEffect,
  useRef,
  useState,
} from "react";
import type { Fetcher } from "react-router";

import { useIsomorphicLayoutEffect } from "#/core/infra/component/use-isomorphic-layout-effect";

// How long `saved` stays on once a save is back.
const SAVED_FOR_MS = 1000;

export interface AutoSave {
  /**
   * Say there is a change to save: it is sent at once, or, while a save is on
   * its way, as soon as that one is back, so only one is ever under way and
   * the last change is the last one sent.
   */
  changed: () => void;
  /** A change is waiting to be sent, or one sent is not back yet. */
  saving: boolean;
  /** A save came back, and nothing changed since: for a second. */
  saved: boolean;
}

/** Where the last save sent is: `answered` is before the page shows its answer. */
type Sent = "no" | "away" | "answered";

/**
 * Saves an editor's changes as they are made. `save` submits them to a fetcher,
 * whose state this takes, and returns the promise of that submit.
 *
 * A save is back when its promise is, and the fetcher is idle. The state alone
 * won't do: the router changes it in a transition, so a save answered quickly
 * goes from idle to idle and is never seen busy. Nor will the promise: it is back
 * before the page shows the answer, which the next save may need.
 */
export function useAutoSave(
  state: Fetcher["state"],
  save: () => Promise<void>,
): AutoSave {
  const saveRef = useRef(save);
  useIsomorphicLayoutEffect(() => {
    saveRef.current = save;
  });
  const [dirty, setDirty] = useState(false);
  const [sent, setSent] = useState<Sent>("no");
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    if (sent === "answered" && state === "idle") {
      setSent("no");
      setSaved(!dirty);
    }
  }, [state, sent, dirty]);

  useEffect(() => {
    if (dirty && sent === "no") {
      setDirty(false);
      setSent("away");
      // In a transition, as the router's own, so it does not overtake the answer.
      void saveRef
        .current()
        .finally(() => startTransition(() => setSent("answered")));
    }
  }, [dirty, sent]);

  useEffect(() => {
    if (!saved) {
      return;
    }
    const timer = setTimeout(() => setSaved(false), SAVED_FOR_MS);
    return () => clearTimeout(timer);
  }, [saved]);

  const changed = useCallback(() => {
    setDirty(true);
    setSaved(false);
  }, []);

  return { changed, saving: dirty || sent !== "no", saved };
}
