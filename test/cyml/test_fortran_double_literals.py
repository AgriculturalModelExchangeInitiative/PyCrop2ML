import pytest
from pycropml.transpiler.antlr_py.to_CASG import to_dictASG


@pytest.mark.parametrize("literal, expected", [("0.0d0", "0.0e0"),
    ("2.6D-1", "2.6e-1"), ("1.0e0", "1.0e0"), ("2", "2")])
def test_fortran_numeric_literals(literal, expected):
    code = f"subroutine model_test(x)\nreal, intent(out) :: x\nx = {literal}\nend subroutine model_test\n"
    tree = to_dictASG(code, "f90")
    def walk(value):
        if isinstance(value, dict):
            yield value
            for child in value.values():
                yield from walk(child)
        elif isinstance(value, list):
            for child in value:
                yield from walk(child)
    assignments = [node for node in walk(tree) if node.get("type") == "assignment"]
    assert len(assignments) == 1
    assert assignments[0]["value"]["value"] == expected
    assert assignments[0]["value"]["pseudo_type"] == ("int" if literal == "2" else "float")


def test_metadata_preserves_negative_minimum():
    from pycropml.transpiler.antlr_py.extract_metadata_from_comment import attval
    assert attval("! ** min : -50.0")["min"] == "-50.0"
