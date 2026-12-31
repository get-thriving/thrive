import { useCallback, useEffect, useRef, useState } from "react";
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

/**
 * Saves an editor's changes as they are made, with the fetcher `save` submits
 * to. A save is back when the fetcher, busy with it, is idle again: an idle
 * fetcher right after the submit has not started yet, and its data, from the
 * save before, says nothing about this one.
 */
export function useAutoSave(
  state: Fetcher["state"],
  save: () => void,
): AutoSave {
  const saveRef = useRef(save);
  useIsomorphicLayoutEffect(() => {
    saveRef.current = save;
  });
  const [dirty, setDirty] = useState(false);
  const [sent, setSent] = useState(false);
  const [saved, setSaved] = useState(false);
  const previous = useRef(state);

  useEffect(() => {
    const was = previous.current;
    previous.current = state;
    if (sent && was !== "idle" && state === "idle") {
      setSent(false);
      setSaved(!dirty);
    }
  }, [state, sent, dirty]);

  useEffect(() => {
    if (dirty && !sent) {
      setDirty(false);
      setSent(true);
      saveRef.current();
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

  return { changed, saving: dirty || sent, saved };
}
