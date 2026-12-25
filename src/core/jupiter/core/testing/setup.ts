// What every TypeScript unit test of core runs with (ADR 0027): the Testing
// Library matchers (`toBeInTheDocument` and the like), a clean page and fresh
// fakes after each test. Animations are skipped: the page has no layout to
// move, and one still running when a test ends is canceled with an error.
// framer-motion runs some on the element itself (the Web Animations API),
// which skipping them does not reach: without `animate` on elements it runs
// them all itself.
//
// happy-dom gives a button inside a form that form even when the button's
// `form` attribute names another one, and a click submits the wrong form. A
// browser goes by the attribute. The actions a card lends its column's header
// are such buttons: they sit in the panel's form and submit the card's.
//
// A whole page can take more than the second Testing Library waits by default
// to show, the first time a test file renders it and with the other files
// running at the same time, and a save and the reload after it more than three
// on a busy CI runner; `findBy...` and `waitFor` wait up to ten, short of the
// fifteen a test may take (`TS_TEST_TIMEOUT` in `tasks/test.sh`). Waiting
// longer costs a test nothing unless it is failing anyway.
import "@testing-library/jest-dom/vitest";

import { cleanup, configure } from "@testing-library/react";
import { MotionGlobalConfig } from "framer-motion";
import { afterEach, vi } from "vitest";

configure({ asyncUtilTimeout: 10000 });

MotionGlobalConfig.skipAnimations = true;
if (typeof Element !== "undefined") {
  delete (Element.prototype as Partial<Element>).animate;
}

if (typeof HTMLButtonElement !== "undefined") {
  const enclosingForm = Object.getOwnPropertyDescriptor(
    HTMLButtonElement.prototype,
    "form",
  )!.get!;
  Object.defineProperty(HTMLButtonElement.prototype, "form", {
    configurable: true,
    get(this: HTMLButtonElement) {
      const id = this.getAttribute("form");
      if (id === null) {
        return enclosingForm.call(this);
      }
      return this.isConnected ? this.ownerDocument.getElementById(id) : null;
    },
  });
}

afterEach(() => {
  cleanup();
  // Back to what each `vi.fn` was made with: the fake API client fails on any
  // call again, until the next test says what it returns.
  vi.resetAllMocks();
});
