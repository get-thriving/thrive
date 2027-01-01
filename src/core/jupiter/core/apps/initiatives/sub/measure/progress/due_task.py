"""One time a habit or a chore was due."""

from dataclasses import dataclass

from jupiter.framework.base.adate import ADate


@dataclass(frozen=True)
class DueTask:
    """One time a habit or a chore was due, and when it was done, if it was."""

    due_on: ADate
    done_on: ADate | None

    def is_to_judge(self, open_day: ADate) -> bool:
        """Whether it says something already: it is done, or its day is over."""
        return self.done_on is not None or self.due_on < open_day
