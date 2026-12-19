"""Tests for the security annotations."""

from jupiter.framework.secure import secure_class


def test_secure_class_leaves_the_class_as_it_is() -> None:
    """The mark is for readers and tools, not for the runtime."""

    class _Thing:
        pass

    assert secure_class(_Thing) is _Thing
