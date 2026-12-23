// What every TypeScript unit test of core runs with (ADR 0027): the Testing
// Library matchers (`toBeInTheDocument` and the like), a clean page and fresh
// fakes after each test. Animations are skipped: the page has no layout to
// move, and one still running when a test ends is canceled with an error.
import "@testing-library/jest-dom/vitest";

import { cleanup } from "@testing-library/react";
import { MotionGlobalConfig } from "framer-motion";
import { afterEach, vi } from "vitest";

MotionGlobalConfig.skipAnimations = true;

afterEach(() => {
  cleanup();
  // Back to what each `vi.fn` was made with: the fake API client fails on any
  // call again, until the next test says what it returns.
  vi.resetAllMocks();
});
