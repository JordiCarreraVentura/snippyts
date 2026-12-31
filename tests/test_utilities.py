import pytest

from src.snippyts.utilities import tryline


class CustomError(Exception):
    pass


def test_tryline_returns_call_result():
    assert tryline(lambda x, y: x + y, CustomError, 1, 2) == 3


def test_tryline_wraps_exception_and_preserves_cause():
    with pytest.raises(CustomError) as exc_info:
        tryline(lambda x: x + 1, CustomError, "text")
    assert isinstance(exc_info.value.__cause__, TypeError)
    assert exc_info.value.args == ("text",)
