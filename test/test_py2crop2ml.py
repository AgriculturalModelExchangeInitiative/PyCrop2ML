import shutil
from pathlib import Path

from pycropml.cyml import transpile_component


MODELS = Path(__file__).parent / "Models"


def test_python_component_can_be_transpiled_to_crop2ml(tmp_path):
    """Transpile a copied Python component without modifying its fixture."""
    source = MODELS / "SQ_Energy_Balance_py"
    package = tmp_path / source.name
    shutil.copytree(source, package, ignore=shutil.ignore_patterns("crop2ml"))

    transpile_component(package, package, "py")

    crop2ml_directory = package / "crop2ml"
    assert list(crop2ml_directory.glob("unit*.xml"))
    assert list(crop2ml_directory.glob("composition.*.xml"))


def test_the_package_is_stated_on_its_own_and_not_only_inside_modelid(tmp_path):
    """Every generated root carries ``package``.

    ``modelid`` and ``id`` carry the package too, concatenated with the model
    name, but splitting them back is ambiguous once the namespace has more than
    one segment: "A.B.C.Model" may come from "A.B" or from "A.B.C", and nothing
    in the identifier says which. ``package`` answers it outright.

    A ``<Model>`` reference inside a composition must *not* get the attribute
    here: on a reference it means "resolved from another package", and
    ``topology`` imports a module of that name to find it, so putting it on a
    local model would send the resolver looking for a package that is the one
    being built.
    """
    import xml.etree.ElementTree as ET

    source = MODELS / "SQ_Energy_Balance_py"
    package = tmp_path / source.name
    shutil.copytree(source, package, ignore=shutil.ignore_patterns("crop2ml"))

    transpile_component(package, package, "py")
    crop2ml_directory = package / "crop2ml"

    units = sorted(crop2ml_directory.glob("unit*.xml"))
    compositions = sorted(crop2ml_directory.glob("composition.*.xml"))
    assert units and compositions

    declared = set()
    for path in units:
        root = ET.parse(path).getroot()
        assert root.get("package"), path.name
        assert root.get("modelid") == "%s.%s" % (root.get("package"),
                                                 root.get("name"))
        declared.add(root.get("package"))
    for path in compositions:
        root = ET.parse(path).getroot()
        assert root.get("package"), path.name
        assert root.get("id") == "%s.%s" % (root.get("package"),
                                            root.get("name"))
        declared.add(root.get("package"))
        for reference in root.iter("Model"):
            assert reference.get("package") is None, reference.get("name")
            assert reference.get("package_name") is None, reference.get("name")

    assert len(declared) == 1, declared
