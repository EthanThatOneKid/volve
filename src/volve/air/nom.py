"""Nom object.

Anonymous logex 'function' declaration (similar to a lambda expression).
"""

from .pod import Pod
from .logex import Logex


class Nom:
    """Nominal object (anonymous Pod value).

    Can be assigned to a variable and used to construct Pod objects by
    implicitly coercing logical expressions.

    _ is the recommended convention
    For example: _ = Nom()
    """
    def __lt__(self, other) -> Logex:
        return Pod(lambda v: v < other, f"_ < {other!r}")

    def __gt__(self, other) -> Logex:
        return Pod(lambda v: v > other, f"_ > {other!r}")

    def __le__(self, other) -> Logex:
        return Pod(lambda v: v <= other, f"_ <= {other!r}")

    def __ge__(self, other) -> Logex:
        return Pod(lambda v: v >= other, f"_ >= {other!r}")


