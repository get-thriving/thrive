import { useCallback, useEffect, useRef, useState } from "react";
import { useFetcher } from "react-router";

import type { SomeErrorNoData } from "#/core/infra/action-result";
import { useAutoSave } from "#/core/infra/component/use-auto-save";

/**
 * Where a row of an inline editor is (ADR 0029).
 *
 * - `idle`: nothing to say, what is shown is what is saved.
 * - `saving`: a change is on its way.
 * - `saved`: the last change is back, for a moment.
 * - `held`: the change is not sent, because it would be refused as it is.
 * - `failed`: the change was sent and refused, or did not get there.
 */
export type InlineRowState = "idle" | "saving" | "saved" | "held" | "failed";

export interface InlineRowOptions<V> {
  /** The route whose action takes the row, with `intent=row`. */
  action: string;
  /** Which row this is, as the action knows it. */
  row: string;
  /** The value as the server has it now. */
  saved: V;
  /** The form fields that carry a value of the row. */
  toFields: (value: V) => Record<string, string>;
  /** Why the value would be refused, or null when it may be sent. */
  validate?: (value: V) => string | null;
}

export interface InlineRow<V> {
  value: V;
  state: InlineRowState;
  /** What was refused, or why the value is held. */
  message: string | null;
  /** Change what is shown, without saving: for a text box being typed in. */
  edit: (value: V) => void;
  /**
   * Save a value, or what is shown when none is given. With `afterMs`, only
   * once nothing else has changed for that long: for typing.
   */
  commit: (value?: V, afterMs?: number) => void;
  /** Whether there is a saved change to put back. */
  canUndo: boolean;
  /** Put back the value from before the last change saved. */
  undo: () => void;
  /** Send the change that failed again. */
  retry: () => void;
  /** Show the saved value again, dropping a change held or refused. */
  revert: () => void;
  /** How many saves came back saved: for a test to wait for the next one. */
  savedCount: number;
}

function sameValue<V>(a: V, b: V): boolean {
  return JSON.stringify(a) === JSON.stringify(b);
}

/** How long Undo is offered after a save. */
export const UNDO_FOR_MS = 5000;

/**
 * One row of an inline editor: the fields that save together, as one update
 * of only those fields.
 *
 * The row shows its own value while it is being edited or saved. Once the
 * server's value changes and nothing is pending, it shows that instead, so a
 * change made elsewhere comes through.
 */
export function useInlineRow<V>(options: InlineRowOptions<V>): InlineRow<V> {
  const fetcher = useFetcher<SomeErrorNoData | { theType: string }>();
  const [value, setValue] = useState<V>(options.saved);
  const valueRef = useRef<V>(options.saved);
  const [held, setHeld] = useState<string | null>(null);
  const [undoTo, setUndoTo] = useState<V | null>(null);
  const [sentOnce, setSentOnce] = useState(false);
  const lastCommitted = useRef<V>(options.saved);
  const [savedCount, setSavedCount] = useState(0);

  const optionsRef = useRef(options);
  optionsRef.current = options;

  const autoSave = useAutoSave(fetcher.state, () => {
    const { action, row, toFields } = optionsRef.current;
    return fetcher.submit(
      { intent: "row", row, ...toFields(valueRef.current) },
      { method: "post", action },
    );
  });

  const refused =
    sentOnce &&
    !autoSave.saving &&
    fetcher.data !== undefined &&
    fetcher.data.theType === "some-error-no-data"
      ? (fetcher.data as SomeErrorNoData)
      : null;
  const refusedMessage =
    refused === null
      ? null
      : (refused.globalError ??
        Object.values(refused.fieldErrors)[0] ??
        "Not saved");

  // A new value from the server is shown once nothing is pending: after a
  // save is back (it may have tidied the value), or when it changed
  // elsewhere. Until the server says otherwise, what was saved stays on show,
  // and a change held or refused stays too, to be fixed or put back.
  const savedKey = JSON.stringify(options.saved);
  const shownSavedKey = useRef(savedKey);
  const pending = autoSave.saving || held !== null || refused !== null;
  useEffect(() => {
    if (pending || savedKey === shownSavedKey.current) {
      return;
    }
    shownSavedKey.current = savedKey;
    const saved = JSON.parse(savedKey) as V;
    valueRef.current = saved;
    lastCommitted.current = saved;
    setValue(saved);
  }, [savedKey, pending]);

  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const cancelTimer = useCallback(() => {
    if (timer.current !== null) {
      clearTimeout(timer.current);
      timer.current = null;
    }
  }, []);
  useEffect(() => cancelTimer, [cancelTimer]);

  const edit = useCallback(
    (next: V) => {
      cancelTimer();
      valueRef.current = next;
      setValue(next);
    },
    [cancelTimer],
  );

  const send = useCallback(
    (next: V, recordUndo: boolean) => {
      valueRef.current = next;
      setValue(next);
      const why = optionsRef.current.validate?.(next) ?? null;
      setHeld(why);
      if (why !== null) {
        return;
      }
      if (sameValue(next, lastCommitted.current) && refused === null) {
        return;
      }
      setUndoTo(recordUndo ? lastCommitted.current : null);
      lastCommitted.current = next;
      setSentOnce(true);
      autoSave.changed();
    },
    [autoSave, refused],
  );
  const sendRef = useRef(send);
  sendRef.current = send;

  const commit = useCallback(
    (next?: V, afterMs?: number) => {
      cancelTimer();
      const theValue = next === undefined ? valueRef.current : next;
      if (afterMs === undefined) {
        send(theValue, true);
        return;
      }
      valueRef.current = theValue;
      setValue(theValue);
      timer.current = setTimeout(() => {
        timer.current = null;
        sendRef.current(valueRef.current, true);
      }, afterMs);
    },
    [cancelTimer, send],
  );

  const undo = useCallback(() => {
    if (undoTo !== null) {
      send(undoTo, false);
    }
  }, [send, undoTo]);

  const retry = useCallback(() => {
    setSentOnce(true);
    autoSave.changed();
  }, [autoSave]);

  const revert = useCallback(() => {
    const saved = JSON.parse(savedKey) as V;
    valueRef.current = saved;
    lastCommitted.current = saved;
    setValue(saved);
    setHeld(null);
    setSentOnce(false);
  }, [savedKey]);

  const savedNow =
    autoSave.saved && fetcher.data?.theType !== "some-error-no-data";
  useEffect(() => {
    if (savedNow) {
      setSavedCount((count) => count + 1);
    }
  }, [savedNow]);

  // Undo is for the change just made: it is offered for a few seconds after
  // each save, then goes.
  const [undoOpen, setUndoOpen] = useState(false);
  useEffect(() => {
    if (savedCount === 0) {
      return;
    }
    setUndoOpen(true);
    const undoTimer = setTimeout(() => setUndoOpen(false), UNDO_FOR_MS);
    return () => clearTimeout(undoTimer);
  }, [savedCount]);

  let state: InlineRowState = "idle";
  if (held !== null) {
    state = "held";
  } else if (autoSave.saving) {
    state = "saving";
  } else if (refused !== null) {
    state = "failed";
  } else if (savedNow) {
    state = "saved";
  }

  return {
    value,
    state,
    message: held ?? refusedMessage,
    edit,
    commit,
    canUndo:
      undoOpen && undoTo !== null && state !== "saving" && state !== "failed",
    undo,
    retry,
    revert,
    savedCount,
  };
}
