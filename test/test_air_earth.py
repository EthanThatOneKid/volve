"""Characterization tests: pin what AIR and EARTH do today so later changes cannot move it.

Some assertions pin behaviour that looks unintended. Those live in tests named ``test_quirk_*``.
Change them deliberately, together with the code.
Also observed, not pinned: ``'x' in Indexer()['v']`` is always true, and ``o`` is unhashable.
"""

import pytest

from volve import Agex, IndexPath, Indexer, Logex, Nom, Pod, o
from volve.earth.nest import MultiDimensional

_ = Nom()


@pytest.mark.parametrize(
    "pod, yes, no",
    [(_ < 5, 4, 5), (_ <= 5, 5, 6), (_ > 5, 6, 5), (_ >= 5, 5, 4)],
)
def test_nom_comparisons_build_pods(pod, yes, no):
    assert isinstance(pod, Pod)
    assert pod(yes) is True and pod(no) is False
    assert (pod == yes) is True and (pod != yes) is False


def test_pod_repr_and_copy():
    pod = _ < 18
    assert repr(pod) == "(_ < 18)"
    clone = pod.copy()
    assert clone is not pod and repr(clone) == repr(pod) and clone(3) is True


def test_logex_junctions():
    child, senior = _ < 18, _ > 65
    either = child | senior
    neither = ~either
    assert either(5) and either(70) and not either(40)
    assert neither(40) and not neither(5)
    assert ((_ > 1) & (_ < 3))(2)
    assert repr(~(child & senior)) == "~(_ < 18) & (_ > 65)"
    assert isinstance(either, Logex)


def test_oh_matches_anything_but_none():
    assert o == 0 and o == "" and o == []
    assert (o == None) is False  # noqa: E711 - the behaviour under test


def test_agex_with_witness():
    assert (Agex([1, o, 3]) == [1, 2, 3])() == [True, True, True]
    assert (Agex([1, o, 3]) == [1, None, 3])() == [True, False, True]


def test_agex_with_ellipsis():
    assert (Agex([1, ..., 4, ..., 7]) == [1, 2, 3, 4, 5, 6, 7])() == [True] * 7


def test_agex_against_agex_and_oh():
    assert Agex([1, 2]) == Agex([1, 2])
    assert Agex([1, 2]) == o


def test_agex_length_mismatch():
    with pytest.raises(ValueError):
        Agex([1, 2]) == [1]


def test_multidimensional_indexing():
    data = MultiDimensional({"item": [{"n": "a"}, {"n": "b"}]})
    assert data["item", :, "n"] == ["a", "b"]
    assert data["item", [0, 1], "n"] == ["a", "b"]
    assert data["nope", "x"] is None
    assert data["item", 9] is None
    assert MultiDimensional([[[1, 2], [3, 4]], [[5, 6], [7, 8]]])[:, :, 1] == [[2, 4], [6, 8]]
    assert MultiDimensional({"a": {"b": 1}, "c": 2})[[Indexer()["a", "b"], "c"]] == [1, 2]


def test_indexer_builds_paths():
    path = Indexer()["a", :, "b"]
    assert isinstance(path, IndexPath)
    assert path.path == ("a", slice(None), "b")


def test_quirk_agex_without_wildcards_is_false():
    # Falls through to `NotImplemented`, so Python compares identities.
    assert (Agex([1, 2]) == [1, 2]) is False


def test_chained_pod_comparison_raises():
    # Python expands `18 <= _ < 65` to `(18 <= _) and (_ < 65)`, asking the first Pod for its truth.
    with pytest.raises(TypeError, match="no truth value"):
        18 <= _ < 65
    working_age = (_ >= 18) & (_ < 65)
    assert working_age(18) and not working_age(17) and not working_age(65)


def test_quirk_nom_equality_is_a_plain_bool():
    assert (_ == 1) is False


def test_indexpath_less_than():
    condition = (Indexer()["v"] < 5).condition
    assert condition(4) is True and condition(10) is False


def test_quirk_multidimensional_ignores_path_conditions():
    data = MultiDimensional({"item": [{"v": 1}, {"v": 50}]})
    assert data["item", :, Indexer()["v"] == 50] == [1, 50]


def test_tuple_in_key_list_gives_one_result():
    data = MultiDimensional({"a": {"b": 1}, "c": 2})
    assert data[[("a", "b"), "c"]] == [1, 2]
    assert data[[("a", "missing"), Indexer()["a", "b"]]] == [None, 1]


def test_quirk_slicing_a_dict_raises():
    # TypeError on 3.11; slices became hashable in 3.12, so it is a KeyError there.
    with pytest.raises((TypeError, KeyError)):
        MultiDimensional({"q": {"score": 1}})[:, "score"]
