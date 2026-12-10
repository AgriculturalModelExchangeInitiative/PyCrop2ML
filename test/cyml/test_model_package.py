"""Reading rule of the `package` attribute of ModelUnit/ModelComposition."""

from pycropml.modelunit import (ModelUnit, model_package_of,
                                model_package)


def test_declared_package_wins():
    assert model_package("STICS.ET.NetRadiation", "STICS.ET") == "STICS.ET"


def test_declared_package_resolves_what_the_split_cannot():
    # The same identifier, two legitimate packages. Only the attribute tells.
    identifier = "STICS.ET.Penman.NetRadiation"
    assert model_package(identifier, "STICS.ET") == "STICS.ET"
    assert model_package(identifier, "STICS.ET.Penman") == "STICS.ET.Penman"


def test_without_the_attribute_the_former_behaviour_is_kept():
    # What every reader did before the attribute existed, unchanged.
    assert model_package("Monica_SoilTemp.SoilTemperature") == "Monica_SoilTemp"
    assert model_package("SSM.PotentialEvapotranspiration") == "SSM"
    assert model_package("STICS.ET.Penman.NetRadiation") == "STICS.ET.Penman"


def test_an_identifier_without_a_dot_is_the_package():
    assert model_package("SoilTemperature") == "SoilTemperature"


def test_an_empty_or_missing_identifier_is_not_an_error():
    assert model_package("") == ""
    assert model_package(None) == ""


def test_an_empty_attribute_falls_back():
    for empty in ("", None):
        assert model_package("SSM.Pet", empty) == "SSM"


def test_a_parsed_unit_without_the_attribute():
    # ModelDefinition sets every XML attribute on the instance.
    unit = ModelUnit({"name": "NetRadiation",
                      "modelid": "STICS.ET.Penman.NetRadiation",
                      "version": "1.0"})
    assert model_package_of(unit) == "STICS.ET.Penman"


def test_a_parsed_unit_with_the_attribute():
    unit = ModelUnit({"name": "NetRadiation",
                      "modelid": "STICS.ET.NetRadiation",
                      "version": "1.0",
                      "package": "STICS.ET"})
    assert unit.package == "STICS.ET"
    assert model_package_of(unit) == "STICS.ET"


def test_a_composition_is_read_through_its_id():
    from pycropml.composition import ModelComposition
    compo = ModelComposition({"name": "SticsPenman",
                              "id": "STICS.ET.SticsPenman",
                              "package": "STICS.ET"})
    assert model_package_of(compo) == "STICS.ET"


# --- <Model> references inside a composition ------------------------------

def _reference(**attrib):
    """A parsed <Model> element, through the real parser path."""
    from xml.etree import ElementTree
    from pycropml.composition import ModelParser
    attrib.setdefault("name", "NetRadiation")
    attrib.setdefault("id", "STICS.ET.NetRadiation")
    attrib.setdefault("filename", "unit.NetRadiation.xml")
    element = ElementTree.Element("Model", attrib)
    parser = ModelParser.__new__(ModelParser)
    parser._modelcompo = type("C", (), {"model": []})()
    parser.Model(element)
    return parser._modelcompo.model[0]


def test_a_reference_declaring_package():
    from pycropml.modelunit import model_package_of
    ref = _reference(package="STICS.ET")
    assert model_package_of(ref) == "STICS.ET"


def test_package_name_is_read_as_the_former_spelling():
    from pycropml.modelunit import model_package_of
    ref = _reference(package_name="Monica_SoilTemp",
                     id="Monica_SoilTemp.SoilTemperature")
    assert model_package_of(ref) == "Monica_SoilTemp"


def test_a_reference_with_neither_falls_back_on_the_identifier():
    from pycropml.modelunit import model_package_of
    assert model_package_of(_reference()) == "STICS.ET"


def test_the_two_spellings_resolve_the_same_way():
    """`package` and `package_name` are read alike.

    `Models.package` is what topology branches on, so a reference declaring
    either attribute names the package its model is resolved from. The
    attribute as written is kept separately, for round-tripping only.
    """
    by_package = _reference(package="Monica_SoilTemp")
    by_former = _reference(package_name="Monica_SoilTemp")
    assert by_package.package == by_former.package == "Monica_SoilTemp"
    assert by_package.package_name is None
    assert by_former.package_name == "Monica_SoilTemp"


def test_neither_spelling_means_a_model_of_this_package():
    ref = _reference()
    assert ref.package is None
    assert ref.package_name is None


def test_package_wins_over_package_name_for_provenance():
    from pycropml.modelunit import model_package_of
    ref = _reference(package="STICS.ET", package_name="Stics_ET_dist")
    assert model_package_of(ref) == "STICS.ET"
    assert ref.package_name == "Stics_ET_dist"   # locator untouched
