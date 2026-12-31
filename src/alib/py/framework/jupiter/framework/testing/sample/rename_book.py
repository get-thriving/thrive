"""The arguments of renaming a book."""

from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.testing.sample.book_name import BookName
from jupiter.framework.testing.sample.isbn import Isbn
from jupiter.framework.update_action import UpdateAction
from jupiter.framework.use_case_io import UseCaseArgsBase, use_case_args


@use_case_args
class RenameBookArgs(UseCaseArgsBase):
    """Rename book args."""

    ref_id: EntityId
    name: UpdateAction[BookName]
    isbn: UpdateAction[Isbn | None]
