"""Pod object.

Pod - Atomic predicate expression (terminal/leaf node).
"""

from .logex import Logex
from collections.abc import Callable, Sequence


class Pod(Logex):
    """Atomic predicate for a Logex.

    The Pod class acts as the terminal node of the class tree which wraps a
    single predicate closure into an atomic Logex object.

    Arg:
        clo (Callable): Closure object for executing comparisons
        desc (str): String representation
    """
    def __init__(self, clo: Callable, desc: str) -> None:
        self._clo = clo
        self._desc = desc

    def __call__(self, value: object) -> bool:
        return self._clo(value)

    def __repr__(self) -> str:
        return f"({self._desc})"

    def copy(self) -> Logex:
        return Pod(self._clo, self._desc)

