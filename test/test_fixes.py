"""Unit test"""

import pytest

from volve import Indexer, Nom
from volve.earth.nest import MultiDimensional

_ = Nom()


def test_multidimensional_indexing():
    data = MultiDimensional({"item": [{"n": "a"}, {"n": "b"}]})
    assert data["item", :, "n"] == ["a", "b"]
