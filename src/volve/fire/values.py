"""How FIRE compares values.

``None`` is *unknown*, as in Cypher and SPARQL. Values of different kinds are never
equal and cannot be ordered, so ``True``, ``1`` and ``"1"`` stay distinct even though
Python would treat the first two as equal.
"""

from datetime import date, datetime
from decimal import Decimal

_KIND_ORDER = ("boolean", "number", "string", "date", "datetime", "node", "edge", "list")


def kind(value: object) -> str:
    # bool before int, and datetime before date: each is a subclass of the other.
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, (int, float, Decimal)):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, datetime):
        return "datetime"
    if isinstance(value, date):
        return "date"
    if isinstance(value, list):
        return "list"
    from .graph import Edge, Node
    if isinstance(value, Node):
        return "node"
    if isinstance(value, Edge):
        return "edge"
    raise TypeError(f"unsupported value: {value!r}")


def promote(left, right):
    """Numeric promotion as in XPath: if either side is a float, compare as floats."""
    if isinstance(left, float) or isinstance(right, float):
        return float(left), float(right)
    return left, right


def equals(left: object, right: object) -> bool | None:
    if left is None or right is None:
        return None
    if kind(left) != kind(right):
        return False
    if kind(left) == "number":
        left, right = promote(left, right)
    return left == right


def ordered(compare, left: object, right: object) -> bool | None:
    if left is None or right is None:
        return None
    if kind(left) != kind(right) or kind(left) in ("node", "edge", "list"):
        return None
    if kind(left) == "number":
        left, right = promote(left, right)
    return compare(left, right)


def arithmetic(op: str, left: object, right: object):
    """``+ - * /`` on numbers. Anything else, including division by zero, is unknown."""
    if left is None or right is None or kind(left) != "number" or kind(right) != "number":
        return None
    if op == "/":
        return None if right == 0 else float(left) / float(right)
    left, right = promote(left, right)
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    return left * right


def distinct_key(value: object) -> tuple:
    """A hashable identity for DISTINCT, grouping and equality of properties."""
    if value is None:
        return ("null",)
    name = kind(value)
    if name in ("node", "edge"):
        return (name, value.id)
    if name == "list":
        return (name, tuple(distinct_key(item) for item in value))
    return (name, value)


def sort_key(value: object) -> tuple:
    """A total order for ORDER BY. Nulls sort last ascending and first descending (Cypher)."""
    if value is None:
        return (1,)
    name = kind(value)
    if name in ("node", "edge"):
        return (0, _KIND_ORDER.index(name), value.id)
    if name == "list":
        return (0, _KIND_ORDER.index(name), tuple(sort_key(item) for item in value))
    return (0, _KIND_ORDER.index(name), value)
