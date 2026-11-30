"""The package imports cleanly and without side effects."""

import ast
import importlib
import pathlib
import subprocess
import sys

import pytest

import volve

SRC = pathlib.Path(__file__).resolve().parent.parent / "src"

# Notebook-style scratch files that have never been importable (syntax errors).
# They are left untouched; see RESEARCH.md. Remove an entry once its file is fixed.
SCRATCH_MODULES = {"volve.air.regex", "volve.air._keyword_bool"}

MODULES = sorted(
    ".".join(path.relative_to(SRC).with_suffix("").parts).removesuffix(".__init__")
    for path in (SRC / "volve").rglob("*.py")
)


def test_all_names_exist():
    for name in volve.__all__:
        assert hasattr(volve, name), name


def test_star_import():
    namespace = {}
    exec("from volve import *", namespace)
    assert set(volve.__all__) <= set(namespace)


@pytest.mark.parametrize("module", [m for m in MODULES if m not in SCRATCH_MODULES])
def test_module_imports(module):
    importlib.import_module(module)


@pytest.mark.parametrize("module", sorted(SCRATCH_MODULES))
def test_scratch_module_is_still_unimportable(module):
    with pytest.raises(SyntaxError):
        importlib.import_module(module)


def test_import_is_silent_in_a_fresh_interpreter():
    code = f"import sys; sys.path.insert(0, {str(SRC)!r}); import volve, volve.earth.nest, volve.volve"
    done = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True, check=True)
    assert done.stdout == "" and done.stderr == ""


def test_the_fire_core_and_cypher_need_no_third_party_package():
    code = (f"import sys; sys.path.insert(0, {str(SRC)!r}); import volve, volve.fire, volve.fire.cypher; "
            "print('rdflib' in sys.modules or 'neo4j' in sys.modules)")
    done = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True, check=True)
    assert done.stdout.strip() == "False"


def test_no_relative_import_escapes_the_package():
    for path in (SRC / "volve").rglob("*.py"):
        if ".".join(path.relative_to(SRC).with_suffix("").parts) in SCRATCH_MODULES:
            continue
        depth = len(path.relative_to(SRC).parts) - 1
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.ImportFrom):
                assert node.level <= depth, f"{path.name}: relative import goes above `volve`"
