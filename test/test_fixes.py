"""Unit test"""

import pytest

from volve import Indexer, Nom
from volve.earth.nest import MultiDimensional

_ = Nom()


def test_multidimensional_indexing():
    data = MultiDimensional({"item": [{"n": "a"}, {"n": "b"}]})
    assert data["item", :, "n"] == ["a", "b"]


def test_chained_pod_comparison_raises():
    with pytest.raises(TypeError, match="no truth value"):
        18 <= _ < 65
    working_age = (_ >= 18) & (_ < 65)
    assert working_age(18) and not working_age(17) and not working_age(65)


def test_indexpath_less_than():
    condition = (Indexer()["v"] < 5).condition
    assert condition(4) is True and condition(10) is False


def test_tuple_in_key_list_gives_one_result():
    data = MultiDimensional({"a": {"b": 1}, "c": 2})
    assert data[[("a", "b"), "c"]] == [1, 2]
