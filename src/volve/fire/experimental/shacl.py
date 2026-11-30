"""EXPERIMENTAL: SHACL validation of Volve graphs, using pySHACL.

pySHACL (https://github.com/RDFLib/pySHACL) does the validating; this module only turns
a Volve graph into RDF and the report into Python objects. It is an optional
dependency::

    pip install "volve[shacl]"

Shapes see the RDF encoding in docs/fire.md. Relationships are ordinary triples, so
parallel edges to one node count once. Edge properties live on ``rdf:Statement``
resources, which a shape can target. As the SHACL standard requires, a shape that
matches no node, or that misspells a ``sh:`` term, passes without complaint.
"""

from __future__ import annotations

from dataclasses import dataclass

import rdflib
from rdflib.namespace import RDF

from ..graph import Graph
from ..rdf import Vocabulary, to_rdf

_SH = rdflib.Namespace("http://www.w3.org/ns/shacl#")


@dataclass(frozen=True)
class Violation:
    """One SHACL validation result."""
    focus: object  # the RDF term that failed
    path: object | None
    constraint: str  # e.g. "MinCount", "Datatype", "Class"
    severity: str  # "Violation", "Warning" or "Info"
    message: str


@dataclass(frozen=True)
class Report:
    """The outcome of validating a graph against SHACL shapes."""
    conforms: bool
    violations: tuple
    graph: rdflib.Graph  # the standard sh:ValidationReport
    text: str


def _local(term, suffix: str = "") -> str:
    return str(term).removeprefix(str(_SH)).removesuffix(suffix)


def validate(data: Graph | rdflib.Graph, shapes: rdflib.Graph | str,
             vocabulary: Vocabulary | None = None, **options) -> Report:
    """Validate a Volve or rdflib graph against shapes (a graph, or Turtle text).

    Extra keyword arguments go to ``pyshacl.validate``, for example ``inference="rdfs"``.
    """
    try:
        import pyshacl
    except ImportError as error:
        raise ImportError('SHACL validation needs pySHACL: pip install "volve[shacl]"') from error

    if isinstance(data, Graph):
        data = to_rdf(data, vocabulary)
    if isinstance(shapes, str):
        # Parsed here so that a string is never treated as a file path or a URL to fetch.
        shapes = rdflib.Graph().parse(data=shapes, format="turtle")
    conforms, report, text = pyshacl.validate(data, shacl_graph=shapes, **options)
    if not isinstance(report, rdflib.Graph):  # pySHACL returns the failure itself
        raise RuntimeError(text)

    violations = []
    for summary in report.subjects(RDF.type, _SH.ValidationReport):
        for result in report.objects(summary, _SH.result):
            violations.append(Violation(
                focus=report.value(result, _SH.focusNode),
                path=report.value(result, _SH.resultPath),
                constraint=_local(report.value(result, _SH.sourceConstraintComponent), "ConstraintComponent"),
                severity=_local(report.value(result, _SH.resultSeverity)),
                message=" ".join(sorted(map(str, report.objects(result, _SH.resultMessage)))),
            ))
    violations.sort(key=lambda v: (str(v.focus), str(v.path), v.constraint, v.message))
    return Report(bool(conforms), tuple(violations), report, text)
