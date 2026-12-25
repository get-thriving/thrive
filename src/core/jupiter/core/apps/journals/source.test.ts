import { JournalSource } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  allowUserChanges,
  journalSourceName,
} from "#/core/apps/journals/source";

describe("journal sources", () => {
  it("names each source", () => {
    expect(journalSourceName(JournalSource.USER)).toBe("User");
    expect(journalSourceName(JournalSource.GENERATED)).toBe("Generated");
  });

  it("lets the user change only the journals they wrote", () => {
    expect(allowUserChanges(JournalSource.USER)).toBe(true);
    expect(allowUserChanges(JournalSource.GENERATED)).toBe(false);
  });
});
