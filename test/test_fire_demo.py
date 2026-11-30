import pathlib
import runpy

DEMO = pathlib.Path(__file__).resolve().parent.parent / "examples" / "fire_demo.py"


def test_the_demo_runs_and_both_backends_agree(capsys, monkeypatch):
    monkeypatch.delenv("VOLVE_NEO4J_TEST_URI", raising=False)  # test_fire_cypher.py covers it
    demo = runpy.run_path(str(DEMO))
    demo["main"]()
    output = capsys.readouterr().out
    assert output.count("identical") == 2
    assert "'friendsOfAFriend': ['Carol', 'Dave', 'Bob', 'Erin']" in output
    assert "{'name': 'Erin', 'age': 52}" in output
    assert "MATCH (n0:`User`)" in output
