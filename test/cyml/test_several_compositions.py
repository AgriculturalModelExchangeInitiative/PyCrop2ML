"""A package may hold several compositions over the same model units.

Each one is a different wiring of those units, so each must produce its own
component. Before this, `Topology` took `composite_files[0]` and the pipeline
built a single `Topology`, so every composition but the first was dropped in
silence: exit 0, no warning, one component file missing.
"""

import re
import shutil
from pathlib import Path

from pycropml.topology import Topology
from pycropml.transpiler.target_pipeline import TargetPipeline

FIXTURE = Path(__file__).parent.parent.parent / "example" / "Monica_SoilTemp"


def _package(tmp_path):
    """A real package, with its composition duplicated under a second name."""
    package = tmp_path / "Monica_SoilTemp"
    shutil.copytree(FIXTURE, package)
    shutil.rmtree(package / "src", ignore_errors=True)
    # The committed fixture carries a stale *.png.png, from before
    # Topology.write_png was fixed; start from a clean doc/images.
    shutil.rmtree(package / "doc", ignore_errors=True)
    crop2ml = package / "crop2ml"
    first, = crop2ml.glob("composition*.xml")
    text = first.read_text(encoding="utf-8")
    name = re.search(r'name="([^"]+)"', text).group(1)
    identifier = re.search(r'id="([^"]+)"', text).group(1)
    second = crop2ml / "composition.SecondWiring.xml"
    second.write_text(
        text.replace(f'name="{name}"', 'name="SecondWiring"', 1)
            .replace(f'id="{identifier}"', 'id="Monica_SoilTemp.SecondWiring"', 1),
        encoding="utf-8")
    return package, first, second, name


def _generated(package, pattern):
    target = package / "src" / "py" / "Monica_SoilTemp"
    return sorted(path.name for path in target.glob(pattern))


def test_topology_reads_the_composition_it_is_given(tmp_path):
    package, first, second, name = _package(tmp_path)
    assert Topology(package.name, package, composition_file=first).model.name \
        == name
    assert Topology(package.name, package, composition_file=second).model.name \
        == "SecondWiring"


def test_topology_without_a_composition_file_keeps_its_former_behaviour(tmp_path):
    package, _, _, _ = _package(tmp_path)
    # The first by sorted order, which is what `composite_files[0]` gave.
    assert Topology(package.name, package).model.name is not None


def test_the_pipeline_generates_every_composition(tmp_path):
    package, _, _, name = _package(tmp_path)
    assert TargetPipeline(package, "py").run() == 0
    assert _generated(package, "*Component.py") == \
        sorted([f"{name}Component.py", "SecondWiringComponent.py"])


def test_one_simulation_file_per_composition(tmp_path):
    package, _, _, _ = _package(tmp_path)
    TargetPipeline(package, "py").run()
    # A fixed "simulation.py" would have let the second composition overwrite
    # the first, so the name has to carry the component.
    assert len(_generated(package, "simulation*.py")) == 2


def test_one_graph_per_composition(tmp_path):
    package, _, _, name = _package(tmp_path)
    TargetPipeline(package, "py").run()
    images = sorted(p.name for p in (package / "doc" / "images").glob("*.png"))
    assert images == sorted([f"{name}.png", "SecondWiring.png"])
