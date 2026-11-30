"""EXPERIMENTAL: a validator for a very small subset of SHACL.

Supported: ``sh:NodeShape`` with ``sh:targetClass`` and ``sh:property``; property shapes
with one IRI ``sh:path`` and ``sh:minCount``, ``sh:maxCount``, ``sh:datatype`` and
``sh:class``. Subclasses are followed through ``rdfs:subClassOf`` in the data.

Anything else raises :class:`UnsupportedShape`, so that a shape this sketch does not
understand is never reported as satisfied. Use a full implementation (pySHACL) for real
validation; it is not a dependency of Volve.

Counts are of distinct RDF values, so parallel edges to one node count once.
"""

from __future__ import annotations

from dataclasses import dataclass

import rdflib
from rdflib import Literal, URIRef
from rdflib.namespace import RDF, RDFS

SH = "http://www.w3.org/ns/shacl#"
_NODE_SHAPE = URIRef(SH + "NodeShape")
_TARGET = URIRef(SH + "targetClass")
_PROPERTY = URIRef(SH + "property")
_PATH = URIRef(SH + "path")
_MIN = URIRef(SH + "minCount")
_MAX = URIRef(SH + "maxCount")
_DATATYPE = URIRef(SH + "datatype")
_CLASS = URIRef(SH + "class")
_XSD_STRING = URIRef("http://www.w3.org/2001/XMLSchema#string")

_ANNOTATIONS = {URIRef(SH + "name"), URIRef(SH + "description"), RDFS.label, RDFS.comment}
_SHAPE_TERMS = {RDF.type, _TARGET, _PROPERTY, *_ANNOTATIONS}
_PROPERTY_TERMS = {_PATH, _MIN, _MAX, _DATATYPE, _CLASS, *_ANNOTATIONS}


class UnsupportedShape(ValueError):
    pass


@dataclass(frozen=True)
class Violation:
    focus: object
    path: URIRef
    constraint: str
    message: str


def _single(shapes: rdflib.Graph, shape, predicate):
    found = list(shapes.objects(shape, predicate))
    if len(found) > 1:
        raise UnsupportedShape(f"{shape} has several {predicate}")
    return found[0] if found else None


def _count(shapes: rdflib.Graph, shape, predicate) -> int | None:
    value = _single(shapes, shape, predicate)
    if value is None:
        return None
    if not isinstance(value, Literal) or type(value.toPython()) is not int or value.toPython() < 0:
        raise UnsupportedShape(f"{predicate} must be a non-negative integer, got {value!r}")
    return value.toPython()


def _check_terms(shapes: rdflib.Graph, shape, allowed: set) -> None:
    unknown = set(shapes.predicates(shape)) - allowed
    if unknown:
        raise UnsupportedShape(f"unsupported on {shape}: {', '.join(sorted(map(str, unknown)))}")


def _classes(data: rdflib.Graph, cls) -> set:
    return set(data.transitive_subjects(RDFS.subClassOf, cls))


def _property_shapes(shapes: rdflib.Graph, shape) -> list:
    result = []
    for node in shapes.objects(shape, _PROPERTY):
        _check_terms(shapes, node, _PROPERTY_TERMS)
        path = _single(shapes, node, _PATH)
        if not isinstance(path, URIRef):
            raise UnsupportedShape("sh:path must be a single IRI (property paths are not supported)")
        result.append((path, _count(shapes, node, _MIN), _count(shapes, node, _MAX),
                       _single(shapes, node, _DATATYPE), _single(shapes, node, _CLASS)))
    return result


def validate(data: rdflib.Graph, shapes: rdflib.Graph) -> list[Violation]:
    """Return the violations; an empty list means the data conforms."""
    node_shapes = sorted(set(shapes.subjects(RDF.type, _NODE_SHAPE)), key=str)
    if not node_shapes:
        raise UnsupportedShape("no sh:NodeShape found")
    properties = set(shapes.objects(None, _PROPERTY))
    for subject, predicate in shapes.subject_predicates():
        if str(predicate).startswith(SH) and subject not in properties and subject not in node_shapes:
            raise UnsupportedShape(f"{subject} uses SHACL terms but is not a typed sh:NodeShape")

    violations: list[Violation] = []
    for shape in node_shapes:
        _check_terms(shapes, shape, _SHAPE_TERMS)
        if set(shapes.objects(shape, RDF.type)) != {_NODE_SHAPE}:
            raise UnsupportedShape(f"{shape} has other types; implicit class targets are not supported")
        targets = list(shapes.objects(shape, _TARGET))
        if not targets:
            raise UnsupportedShape(f"{shape} has no sh:targetClass, so it would check nothing")
        constraints = _property_shapes(shapes, shape)
        focus_nodes = {node for target in targets for cls in _classes(data, target)
                       for node in data.subjects(RDF.type, cls)}
        for focus in sorted(focus_nodes, key=str):
            for path, minimum, maximum, datatype, cls in constraints:
                found = sorted(set(data.objects(focus, path)), key=str)

                def report(constraint: str, message: str) -> None:
                    violations.append(Violation(focus, path, constraint, message))

                if minimum is not None and len(found) < minimum:
                    report("minCount", f"expected at least {minimum} value(s), found {len(found)}")
                if maximum is not None and len(found) > maximum:
                    report("maxCount", f"expected at most {maximum} value(s), found {len(found)}")
                for value in found:
                    if datatype is not None:
                        matches = (isinstance(value, Literal) and not value.language and not value.ill_typed
                                   and (value.datatype or _XSD_STRING) == datatype)
                        if not matches:
                            report("datatype", f"{value.n3()} is not a {datatype}")
                    if cls is not None:
                        types = set(data.objects(value, RDF.type)) if not isinstance(value, Literal) else set()
                        if not types & _classes(data, cls):
                            report("class", f"{value.n3()} is not a {cls}")
    return violations
