"""What createGraph draws, and what it must not draw."""
from types import SimpleNamespace

from pycropml.topology import Topology


def make_topology(names, links):
    topology = object.__new__(Topology)
    topology.model = SimpleNamespace(
        name="Comp",
        model=[SimpleNamespace(name=n) for n in names],
        internallink=[{"source": f"{s}.x", "target": f"{t}.x"} for s, t in links],
    )
    return topology


def test_a_composition_without_links_draws_isolated_nodes_not_self_loops():
    """One unit and no link is a lone node; it used to be a loop on itself."""
    graph = make_topology(["Only"], []).createGraph()
    assert set(graph.nodes()) == {"Only"}
    assert list(graph.edges()) == []


def test_a_unit_no_link_touches_is_still_a_node():
    """It runs, so it has to be visible; add_weighted_edges_from alone hid it."""
    graph = make_topology(["A", "B", "Alone"], [("A", "B")]).createGraph()
    assert set(graph.nodes()) == {"A", "B", "Alone"}
    assert list(graph.edges()) == [("A", "B")]


def test_a_self_loop_is_drawn_when_a_unit_reads_back_its_own_output():
    graph = make_topology(["A", "B"], [("A", "B"), ("A", "A")]).createGraph()
    assert ("A", "A") in graph.edges()


def test_the_weight_counts_the_variables_two_units_share():
    topology = make_topology(["A", "B"], [])
    topology.model.internallink = [
        {"source": "A.x", "target": "B.x"},
        {"source": "A.y", "target": "B.y"},
        {"source": "A.z", "target": "B.z"},
    ]
    graph = topology.createGraph()
    assert graph["A"]["B"]["weight"] == 3
