import pathlib
import runpy

DEMO = pathlib.Path(__file__).resolve().parent.parent / "examples" / "fire_demo.py"


def test_the_demo_runs_and_both_backends_agree(capsys):
    demo = runpy.run_path(str(DEMO))
    demo["main"]()
    output = capsys.readouterr().out
    assert output.count("identical") == 2
    assert "'friendsOfAFriend': ['Carol', 'Dave', 'Bob', 'Erin']" in output
    assert "{'name': 'Erin', 'age': 52}" in output
