import { describe, expect, it } from "vitest";

import { publishOwnerEntityTagName } from "#/core/common/sub/publish/publish-owner-type-name";

describe("publishOwnerEntityTagName", () => {
  it("names a published entity by its kind", () => {
    expect(publishOwnerEntityTagName("Doc")).toBe("Doc");
    expect(publishOwnerEntityTagName("BigPlan")).toBe("Big Plan");
  });

  it("names a full days block as the event it shows", () => {
    expect(publishOwnerEntityTagName("ScheduleEventFullDaysBlock")).toBe(
      "Schedule Event Full Days",
    );
  });

  it("passes on a kind it does not know", () => {
    expect(publishOwnerEntityTagName("Spaceship")).toBe("Spaceship");
  });
});
