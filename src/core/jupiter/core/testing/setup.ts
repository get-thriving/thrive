// What every TypeScript unit test of core runs with (ADR 0027): the Testing
// Library matchers (`toBeInTheDocument` and the like), a clean page and fresh
// fakes after each test.
import "@testing-library/jest-dom/vitest";

import { cleanup } from "@testing-library/react";
import { afterEach, vi } from "vitest";

afterEach(() => {
  cleanup();
  // Back to what each `vi.fn` was made with: the fake API client fails on any
  // call again, until the next test says what it returns.
  vi.resetAllMocks();
});
