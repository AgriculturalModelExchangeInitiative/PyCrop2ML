import warnings
from pathlib import Path
from types import SimpleNamespace

import pytest

from pycropml.topology import Topology


def make_topology(names, links):
    topology = object.__new__(Topology)
    topology.model = SimpleNamespace(
        name="Comp",
        model=[SimpleNamespace(name=n) for n in names],
        internallink=[{"source": f"{s}.x", "target": f"{t}.x"} for s, t in links],
    )
    return topology


def test_no_links_keeps_declaration_order():
    topology = make_topology(["B", "A", "C"], [])
    assert topology.topologicalSort() == ["B", "A", "C"]
    assert topology.model.ord == ["B", "A", "C"]


def test_consistent_order_is_kept_without_warning():
    topology = make_topology(["A", "C", "B"], [("A", "B")])
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert topology.topologicalSort() == ["A", "C", "B"]


def test_unlinked_unit_is_not_dropped():
    topology = make_topology(["A", "B", "Alone"], [("A", "B")])
    assert topology.topologicalSort() == ["A", "B", "Alone"]


def test_the_links_decide_the_order_and_that_is_not_warned_about():
    """The declaration order is not the order; following the links is normal."""
    topology = make_topology(["C", "B", "A"], [("A", "B"), ("B", "C")])
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert topology.topologicalSort() == ["A", "B", "C"]


def test_declaration_order_only_breaks_ties_between_independent_units():
    """Two units neither of which feeds the other may run in either order."""
    topology = make_topology(["B", "A", "End"], [("A", "End"), ("B", "End")])
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert topology.topologicalSort() == ["B", "A", "End"]
    topology = make_topology(["A", "B", "End"], [("A", "End"), ("B", "End")])
    assert topology.topologicalSort() == ["A", "B", "End"]


def test_cycle_keeps_declaration_order():
    topology = make_topology(["A", "B"], [("A", "B"), ("B", "A")])
    with pytest.warns(UserWarning, match="Cyclic"):
        assert topology.topologicalSort() == ["A", "B"]


def test_monica_composition_order():
    root = Path(__file__).resolve().parents[2] / "example" / "Monica_SoilTemp"
    topology = Topology("Monica_SoilTemp", str(root))
    assert topology.topologicalSort() == [
        "NoSnowSoilSurfaceTemperature",
        "WithSnowSoilSurfaceTemperature",
        "SoilTemperature",
    ]
