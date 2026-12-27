"""What a person's tasks were last generated from (ADR 0029)."""

from jupiter.core.common.recurring_task_gen_params import RecurringTaskGenParams
from jupiter.core.common.sub.contacts.sub.contact.name import ContactName
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.value import CompositeValue, value


@value
class PersonSyncedState(CompositeValue):
    """The fields of a person that its tasks are made from, as last synced.

    Its name, which is its contact's and is on its catch up tasks and those of
    its occasions, and its catch up params, whose absence means it has no
    catch up tasks. Its scheduling params are not copied onto the tasks, so a
    change to them leaves the person in sync.
    """

    name: ContactName
    catch_up_params: RecurringTaskGenParams | None
    synced_time: Timestamp

    def same_values_as(self, other: "PersonSyncedState") -> bool:
        """Whether both hold the same values, whenever they were taken."""
        return self.name == other.name and self.catch_up_params == other.catch_up_params
