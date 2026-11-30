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

    def __bool__(self) -> bool:
        # Python reads `18 <= _ < 65` as `(18 <= _) and (_ < 65)`, which would silently
        # return the second Pod alone if the first one counted as true.
        raise TypeError(f"{self!r} has no truth value until it is applied to a value; "
                        "write (_ >= 18) & (_ < 65), not 18 <= _ < 65 or `and`")

    def __repr__(self) -> str:
        return f"({self._desc})"

    def copy(self) -> Logex:
        return Pod(self._clo, self._desc)

