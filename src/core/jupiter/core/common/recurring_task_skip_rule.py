"""The rules for skipping a recurring task."""

from typing import Final, Literal, assert_never, cast, get_args

import pendulum
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.framework.errors import InputValidationError
from jupiter.framework.primitive import Primitive
from jupiter.framework.realm.standard import (
    PrimitiveAtomicValueDatabaseDecoder,
    PrimitiveAtomicValueDatabaseEncoder,
)
from jupiter.framework.value import AtomicValue, value
from pendulum.date import Date

_SkipRuleType = Literal[
    "even",
    "odd",
    "every",
    "custom_daily_rel_weekly",
    "custom_daily_rel_monthly",
    "custom_weekly_rel_yearly",
    "custom_monthly_rel_yearly",
    "custom_quarterly_rel_yearly",
]
_CustomSkipRuleType = Literal[
    "custom_daily_rel_weekly",
    "custom_daily_rel_monthly",
    "custom_weekly_rel_yearly",
    "custom_monthly_rel_yearly",
    "custom_quarterly_rel_yearly",
]

# Each custom rule keeps the tasks of a period whose place in a larger one is
# in a list: its own field, named for it, with what the places are and how many.
_CUSTOM: Final[dict[str, tuple[RecurringTaskPeriod, str, int]]] = {
    "custom_daily_rel_weekly": (RecurringTaskPeriod.DAILY, "day", 7),
    "custom_daily_rel_monthly": (RecurringTaskPeriod.DAILY, "day", 31),
    "custom_weekly_rel_yearly": (RecurringTaskPeriod.WEEKLY, "week", 52),
    "custom_monthly_rel_yearly": (RecurringTaskPeriod.MONTHLY, "month", 12),
    "custom_quarterly_rel_yearly": (RecurringTaskPeriod.QUARTERLY, "quarter", 4),
}
_FIELDS: Final[tuple[str, ...]] = ("every_n_k", *_CUSTOM)


@value
class RecurringTaskSkipRule(AtomicValue[str]):
    """The rules for skipping a recurring task."""

    the_type: _SkipRuleType
    every_n_k: tuple[int, int] | None
    custom_daily_rel_weekly: list[int] | None
    custom_daily_rel_monthly: list[int] | None
    custom_weekly_rel_yearly: list[int] | None
    custom_monthly_rel_yearly: list[int] | None
    custom_quarterly_rel_yearly: list[int] | None

    @staticmethod
    def _of(
        the_type: _SkipRuleType, field_value: tuple[int, int] | list[int] | None = None
    ) -> "RecurringTaskSkipRule":
        """A rule of a type, with the one field it needs, if it needs one."""
        fields: dict[str, tuple[int, int] | list[int] | None] = dict.fromkeys(_FIELDS)
        if the_type == "every":
            fields["every_n_k"] = field_value
        elif the_type in _CUSTOM:
            fields[the_type] = field_value
        return RecurringTaskSkipRule(the_type=the_type, **fields)  # type: ignore[arg-type]

    @staticmethod
    def do_even() -> "RecurringTaskSkipRule":
        """Skip even days."""
        return RecurringTaskSkipRule._of("even")

    @staticmethod
    def do_odd() -> "RecurringTaskSkipRule":
        """Skip odd days."""
        return RecurringTaskSkipRule._of("odd")

    @staticmethod
    def do_every_n_k(n: int, k: int) -> "RecurringTaskSkipRule":
        """Construct a skip rule that skips every n days shifting by k."""
        return RecurringTaskSkipRule._of("every", (n, k))

    @staticmethod
    def do_custom_daily_rel_weekly(days: list[int]) -> "RecurringTaskSkipRule":
        """Skip custom days in a week."""
        return RecurringTaskSkipRule._of("custom_daily_rel_weekly", days)

    @staticmethod
    def do_custom_daily_rel_monthly(days: list[int]) -> "RecurringTaskSkipRule":
        """Skip custom days in a month."""
        return RecurringTaskSkipRule._of("custom_daily_rel_monthly", days)

    @staticmethod
    def do_custom_weekly_rel_yearly(weeks: list[int]) -> "RecurringTaskSkipRule":
        """Skip custom weeks in a year."""
        return RecurringTaskSkipRule._of("custom_weekly_rel_yearly", weeks)

    @staticmethod
    def do_custom_monthly_rel_yearly(months: list[int]) -> "RecurringTaskSkipRule":
        """Skip custom months in a year."""
        return RecurringTaskSkipRule._of("custom_monthly_rel_yearly", months)

    @staticmethod
    def do_custom_quarterly_rel_yearly(quarters: list[int]) -> "RecurringTaskSkipRule":
        """Skip custom quarters in a year."""
        return RecurringTaskSkipRule._of("custom_quarterly_rel_yearly", quarters)

    def is_compatible_with(self, period: RecurringTaskPeriod) -> bool:
        """Check if the skip rule is compatible with the period."""
        if self.the_type in ("even", "odd", "every"):
            return True
        return _CUSTOM[self.the_type][0] == period

    def should_keep(self, period: RecurringTaskPeriod, date: Date) -> bool:
        """Apply the skip rule to a date."""
        match self.the_type:
            case "even":
                return _index_in(period, date) % 2 == 0
            case "odd":
                return _index_in(period, date) % 2 != 0
            case "every":
                n, k = cast(tuple[int, int], self.every_n_k)
                return _index_in(period, date) % n == k
            case (
                "custom_daily_rel_weekly"
                | "custom_daily_rel_monthly"
                | "custom_weekly_rel_yearly"
                | "custom_monthly_rel_yearly"
                | "custom_quarterly_rel_yearly"
            ):
                if not self.is_compatible_with(period):
                    return False
                return _place_in(self.the_type, date) in self._custom_places()
            case _:
                assert_never(self.the_type)

    def _custom_places(self) -> list[int]:
        return cast(list[int], getattr(self, self.the_type))

    def _validate(self) -> None:
        if self.the_type not in get_args(_SkipRuleType):
            raise InputValidationError(f"Invalid skip rule type {self.the_type}")

        needed = "every_n_k" if self.the_type == "every" else self.the_type
        for field in _FIELDS:
            if field == needed:
                if getattr(self, field) is None:
                    raise InputValidationError(f"{field} must be specified")
            elif getattr(self, field) is not None:
                raise InputValidationError(f"{field} must not be specified")

        if self.the_type == "every":
            n, k = cast(tuple[int, int], self.every_n_k)
            if n < 1:
                raise InputValidationError("n must be positive")
            if k < 0:
                raise InputValidationError("k must be non-negative")
            if k >= n:
                raise InputValidationError("k must be less than n")
        elif self.the_type in _CUSTOM:
            _, unit, most = _CUSTOM[self.the_type]
            places = self._custom_places()
            if len(places) == 0:
                raise InputValidationError(f"At least one {unit} must be specified")
            if len(places) > most:
                raise InputValidationError(f"At most {most} {unit}s can be specified")
            if any(place < 1 or place > most for place in places):
                raise InputValidationError(
                    f"{unit.capitalize()}s must be between 1 and {most}"
                )

    def __str__(self) -> str:
        """Transform this to a string version."""
        match self.the_type:
            case "even" | "odd":
                return self.the_type
            case "every":
                n, k = cast(tuple[int, int], self.every_n_k)
                return f"every {n} times, starting from {k}"
            case _:
                label = self.the_type.replace("_rel_", " relative to ").replace(
                    "_", " "
                )
                return f"{label}: {self._custom_places()}"


def _index_in(period: RecurringTaskPeriod, date: Date) -> int:
    """Which one of its period a date is in, counted from an origin."""
    match period:
        case RecurringTaskPeriod.DAILY:
            return date.diff(pendulum.from_timestamp(0).date()).in_days()
        case RecurringTaskPeriod.WEEKLY:
            return date.week_of_year
        case RecurringTaskPeriod.MONTHLY:
            return date.month
        case RecurringTaskPeriod.QUARTERLY:
            return date.quarter
        case RecurringTaskPeriod.YEARLY:
            return date.year
        case _:
            assert_never(period)


def _place_in(the_type: _CustomSkipRuleType, date: Date) -> int:
    """Where a date is in the larger period of a custom rule."""
    match the_type:
        case "custom_daily_rel_weekly":
            return date.isoweekday()
        case "custom_daily_rel_monthly":
            return date.day
        case "custom_weekly_rel_yearly":
            return date.week_of_year
        case "custom_monthly_rel_yearly":
            return date.month
        case "custom_quarterly_rel_yearly":
            return date.quarter
        case _:
            assert_never(the_type)


class RecurringTaskSkipRuleDatabaseEncoder(
    PrimitiveAtomicValueDatabaseEncoder[RecurringTaskSkipRule]
):
    """Encode to a database primitive."""

    def to_primitive(self, value: RecurringTaskSkipRule) -> Primitive:
        """Encode to a primtiive."""
        match value.the_type:
            case "even" | "odd":
                return value.the_type
            case "every":
                n, k = cast(tuple[int, int], value.every_n_k)
                return f"every {n} {k}"
            case _:
                places = " ".join(str(place) for place in value._custom_places())
                return f"{value.the_type} {places}"


class RecurringTaskSkipRuleDatabaseDecoder(
    PrimitiveAtomicValueDatabaseDecoder[RecurringTaskSkipRule]
):
    """Decode from a database primitive."""

    def from_raw_str(self, primitive: str) -> RecurringTaskSkipRule:
        """Decode from a raw string."""
        kind, *args = primitive.strip().split(" ")
        if kind in ("even", "odd") and not args:
            return RecurringTaskSkipRule._of(cast(_SkipRuleType, kind))
        if kind == "every" and len(args) == 2:
            what = "n or k"
        elif kind in _CUSTOM and args:
            what = _CUSTOM[kind][1]
        else:
            raise InputValidationError(f"Invalid format for skip rule '{primitive}'")

        try:
            numbers = [int(arg, base=10) for arg in args]
        except ValueError as err:
            raise InputValidationError(
                f"Invalid {what} value in '{primitive}'"
            ) from err

        if kind == "every":
            return RecurringTaskSkipRule.do_every_n_k(numbers[0], numbers[1])
        return RecurringTaskSkipRule._of(cast(_SkipRuleType, kind), numbers)
