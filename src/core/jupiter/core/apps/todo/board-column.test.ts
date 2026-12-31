import { InboxTaskStatus } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  TODO_BOARD_COLUMNS,
  TodoBoardColumn,
  todoBoardColumnForStatus,
  todoBoardColumnName,
  todoBoardStatusForColumn,
} from "#/core/apps/todo/board-column";

describe("the todo board", () => {
  it("has three named columns", () => {
    expect(TODO_BOARD_COLUMNS.map(todoBoardColumnName)).toEqual([
      "To do",
      "Doing",
      "Done",
    ]);
  });

  it("puts each status in a column", () => {
    expect(todoBoardColumnForStatus(InboxTaskStatus.NOT_STARTED)).toBe(
      TodoBoardColumn.TODO,
    );
    expect(todoBoardColumnForStatus(InboxTaskStatus.BLOCKED)).toBe(
      TodoBoardColumn.TODO,
    );
    expect(todoBoardColumnForStatus(InboxTaskStatus.IN_PROGRESS)).toBe(
      TodoBoardColumn.DOING,
    );
    expect(todoBoardColumnForStatus(InboxTaskStatus.DONE)).toBe(
      TodoBoardColumn.DONE,
    );
    expect(todoBoardColumnForStatus(InboxTaskStatus.NOT_DONE)).toBe(
      TodoBoardColumn.DONE,
    );
  });

  it("gives a task dropped in a column a status that stays in it", () => {
    for (const column of TODO_BOARD_COLUMNS) {
      expect(todoBoardColumnForStatus(todoBoardStatusForColumn(column))).toBe(
        column,
      );
    }
  });
});
