from collections.abc import Hashable
import time

import numpy as np

import src.snippyts.__init__ as INIT

def test_is_nothing_positive_iterable():
    assert INIT.is_nothing([]) == True
    assert INIT.is_nothing(set([])) == True
    assert INIT.is_nothing(dict([])) == True

def test_is_nothing_negative_iterable():
    assert INIT.is_nothing([1]) == False
    assert INIT.is_nothing(set([3, 9])) == False
    assert INIT.is_nothing({"alpha": "a", "beta": "b"}) == False

def test_is_nothing_positive_atomic():
    assert INIT.is_nothing(0) == True
    assert INIT.is_nothing(False) == True
    assert INIT.is_nothing(None) == True
    assert INIT.is_nothing("afefe".replace("afefe", "")) == True
    assert INIT.is_nothing(np.array([])) == True

def test_is_nothing_negative_atomic():
    assert INIT.is_nothing(4) == False
    assert INIT.is_nothing(True) == False
    assert INIT.is_nothing(Hashable) == False
    assert INIT.is_nothing("afefe") == False
    assert INIT.is_nothing(np.array([1, 2, 3])) == False


def test_is_nothing_nan_and_infinity():
    assert INIT.is_nothing(float("nan")) is True
    assert INIT.is_nothing(np.nan) is True
    assert INIT.is_nothing(float("inf")) is False
    assert INIT.is_nothing(float("-inf")) is False


def test_is_nothing_whitespace_and_unsized_iterables():
    assert INIT.is_nothing("   ") is True
    assert INIT.is_nothing((x for x in [1, 2])) is False

def test_timestamp_default_time_long_format():
    import time
    now = time.localtime()
    timestamp = INIT.timestamp()
    assert str(now.tm_year) in timestamp
    assert str(now.tm_sec) in timestamp

def test_timestamp_default_time_short_format():
    now = time.localtime()
    timestamp = INIT.timestamp(seconds=False)
    assert str(now.tm_year) in timestamp
    assert str(now.tm_sec) not in timestamp

def test_timestamp_long_format():
    when = time.struct_time((2024, 3, 4, 5, 6, 7, 0, 0, -1))
    assert INIT.timestamp(when=when) == "20240304_050607"

def test_timestamp_short_format():
    when = time.struct_time((2024, 3, 4, 5, 6, 7, 0, 0, -1))
    assert INIT.timestamp(when=when, seconds=False) == "20240304"

def test_timestamp_param_time_struct_time():
    when = time.mktime((2024, 3, 4, 5, 6, 7, 0, 0, -1))
    assert INIT.timestamp(when=when) == "20240304_050607"

def test_stripstring_lowercase_and_strip():
    assert INIT.stripstring(" . . .!alpha") == "alpha"
    assert INIT.stripstring(" . . .!ALpha") == "alpha"
    assert INIT.stripstring(" . . .!ALPHA  ") == "alpha"

def test_stripstring_blank_nonalpha_disabled():
    assert INIT.stripstring("321_ALPHA??_", blank_nonalpha=False) == "321_alpha"
    assert INIT.stripstring("ALPHA??_!", blank_nonalpha=False) == "alpha"

def test_stripstring_blank_nonalpha_enabled():
    assert INIT.stripstring("ALPHA??_!") == "alpha"
    assert not INIT.stripstring("321_ALPHA??_") == "321_alpha"
    assert not INIT.stripstring("321_ALPHA??_4") == "321_alpha"

def test_stripstring_collapse_blanks():
    assert INIT.stripstring("this  is   a    test") == "this is a test"
    assert INIT.stripstring("this--is--a--test") == "this is a test"
    assert INIT.stripstring("this..is.a.test") == "this is a test"


def test_stripstring_empty_and_non_alphanumeric():
    assert INIT.stripstring("") == ""
    assert INIT.stripstring("!") == ""
    assert INIT.stripstring(" . . .!") == ""
    assert INIT.stripstring("321_ALPHA??_", blank_nonalpha=False) == "321_alpha"
    assert INIT.stripstring("...") == ""
