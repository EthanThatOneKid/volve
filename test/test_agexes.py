"""Unit test"""

import pytest

from volve.air.agex import Agex
from volve.air.oh import o

T = True; F = False

test_cases = [
    Agex([1, ..., 4, ..., 7]) == [1, 2, 3, 4, 5, 6, 7],
    Agex([1, ..., -10, 7, ...]) == [1, 2, 3, 4, 5, 6, 7],
    Agex([0, ..., 4]) == [1, 2, 3, 4],
    Agex([..., 2, ..., 3, 9, ...]) == [2, 5, 2, 3, 9],
    Agex([..., 4, ...]) == [1, None, 4, None],
    Agex([o, o, o, o]) == [1, 2, 3, 4],
]

answers = [
    [T, T, T, T, T, T, T],
    [T, T, T, T, T, F, T],
    [F, T, T, T],
    [T, T, T, T, T],
    [T, F, T, F],
    [T, T, T, T],
]


def test_all():
    for i in range(len(test_cases)):
        assert test_cases[i]() == answers[i]

