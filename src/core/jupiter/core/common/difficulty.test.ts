import { Difficulty } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  compareDifficulty,
  difficultyName,
  inferDurationMinsFromDifficulty,
} from "#/core/common/difficulty";

describe("difficulty", () => {
  it("names each difficulty", () => {
    expect(difficultyName(Difficulty.EASY)).toBe("Easy");
    expect(difficultyName(Difficulty.MEDIUM)).toBe("Medium");
    expect(difficultyName(Difficulty.HARD)).toBe("Hard");
  });

  it("orders them from easy to hard", () => {
    expect(
      [Difficulty.HARD, Difficulty.EASY, Difficulty.MEDIUM].sort(
        compareDifficulty,
      ),
    ).toEqual([Difficulty.EASY, Difficulty.MEDIUM, Difficulty.HARD]);
  });

  it("guesses how long a task takes from how hard it is", () => {
    expect(inferDurationMinsFromDifficulty(Difficulty.EASY)).toBe(15);
    expect(inferDurationMinsFromDifficulty(Difficulty.MEDIUM)).toBe(30);
    expect(inferDurationMinsFromDifficulty(Difficulty.HARD)).toBe(60);
  });
});
