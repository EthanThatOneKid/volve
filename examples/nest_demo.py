"""EARTH demos, moved out of ``volve/earth/nest.py`` so importing it has no side effects.

Run from the repository root::

    PYTHONPATH=src python examples/nest_demo.py

Two of the original demos never ran and are not reproduced here:

* ``G[:, 'score']`` over ``grades`` raises (a dict cannot be sliced).
* The ``space_services`` queries need ``space_services.json``, which is not in the repository.
"""

import pathlib
import runpy

from volve.earth.nest import MultiDimensional, _

data = runpy.run_path(str(pathlib.Path(__file__).resolve().parent.parent / "test" / "data" / "trees.py"))

E = MultiDimensional(data["events"])
print(E["item", :, "method"])
# NOTE: MultiDimensional follows an IndexPath's path but currently ignores its condition.
print(E["item", :, "method", :, "request", "auth", _["value"] == 50])

X = MultiDimensional([
    [[1, 2, 3], [4, 5, 6], [7, 8, 9]],
    [[10, 11, 12], [13, 14, 15], [16, 17, 18]],
    [[19, 20, 21], [22, 23, 24], [25, 26, 27]],
])
print(X[:, :, 2])
