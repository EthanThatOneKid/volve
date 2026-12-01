"""Unit test"""

import pathlib
import runpy

from volve import Indexer
from volve.earth.nest import MultiDimensional


def test_multidimensional_indexing():
    data = MultiDimensional({"item": [{"n": "a"}, {"n": "b"}]})
    assert data["item", :, "n"] == ["a", "b"]


def test_indexpath_less_than():
    condition = (Indexer()["v"] < 5).condition
    assert condition(4) is True and condition(10) is False


def test_tuple_in_key_list_gives_one_result():
    data = MultiDimensional({"a": {"b": 1}, "c": 2})
    assert data[[("a", "b"), "c"]] == [1, 2]


def test_slicing_a_dict_takes_its_values():
    grades = MultiDimensional({"Quiz": {"score": 7}, "Test": {"score": 24}, "Final": {"score": 88}})
    assert grades[:, "score"] == [7, 24, 88]
    assert grades[1:, "score"] == [24, 88]


def test_indexpath_can_be_a_dict_key():
    path = Indexer()["event", 0]
    assert {path: "credentials"}[path] == "credentials"


def test_examples_run():
    runpy.run_path(str(pathlib.Path(__file__).resolve().parent.parent / "examples" / "nest.py"))
