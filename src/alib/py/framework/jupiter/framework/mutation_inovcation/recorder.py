"""Mutation invocation recorders for the application."""

import abc

from jupiter.framework.mutation_inovcation.invocation_record import (
    MutationInvocationRecord,
)
from jupiter.framework.mutation_inovcation.reader import MutationInvocationReader


class MutationInvocationRecorder(MutationInvocationReader, abc.ABC):
    """A special type of recorder for mutations which records the outcome of a particular mutation.

    It is also a reader of what was recorded. Only mutations get the recorder
    itself; the readonly side gets the `MutationInvocationReader`.
    """

    @abc.abstractmethod
    async def record(
        self,
        invocation_record: MutationInvocationRecord,
    ) -> None:
        """Record the invocation of the mutation."""

    @abc.abstractmethod
    async def clear_all(self, context_str: str) -> None:
        """Clear all invocation records for a given context."""
