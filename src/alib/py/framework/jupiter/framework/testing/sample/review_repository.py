"""What the sample domain asks of the storage of reviews."""

import abc

from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import RecordRepository
from jupiter.framework.testing.sample.review import Review


class ReviewRepository(RecordRepository[Review, tuple[EntityId, str]], abc.ABC):
    """The reviews, each found by its book and its reader."""
