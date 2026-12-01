"""Unit test"""

import pathlib
import runpy

from volve import Indexer
from volve.earth.nest import MultiDimensional


def test_multidimensional_indexing():
    data = MultiDimensional({"item": [{"n": "a"}, {"n": "b"}]})
    assert data["item", :, "n"] == ["a", "b"]
