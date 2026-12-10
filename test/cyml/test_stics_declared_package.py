"""How the stics adapter determines the package of an annotated source."""

import pytest

from pycropml import error
from pycropml.transpiler.antlr_py.stics.run import (declared_package,
                                                    file_package,
                                                    package_from_directory)


def _source(tmp_path, **contents):
    files = {}
    for name, text in contents.items():
        path = tmp_path / name
        path.write_text(text, encoding="utf8")
        files[name] = str(path)
    return files


# --- the three rules, in order --------------------------------------------

def test_package_annotation_wins_over_its_former_spelling(tmp_path):
    files = _source(tmp_path, **{
        "a.f90": "!  * Package: A.B\n!  * ModelID: C.D\n"})
    assert declared_package(files, "My_Dir") == "A.B"


def test_the_former_spelling_is_still_read(tmp_path):
    files = _source(tmp_path, **{"a.f90": "!  * ModelID: C.D\n"})
    assert declared_package(files, "My_Dir") == "C.D"


def test_neither_falls_back_on_the_directory(tmp_path):
    files = _source(tmp_path, **{"a.f90": "nothing annotated\n"})
    assert declared_package(files, "My_Dir") == "My.Dir"


# --- the directory rule ----------------------------------------------------

@pytest.mark.parametrize("directory, expected", [
    ("Stics_ET", "Stics.ET"),
    ("Monica_SoilTemp", "Monica.SoilTemp"),
    ("SSM_PET", "SSM.PET"),
    ("Stics_ET_Penman", "Stics.ETPenman"),
])
def test_directory_rule_is_unchanged(directory, expected):
    assert package_from_directory(directory) == expected


@pytest.mark.parametrize("directory", ["pkg", "SiriusQuality-Penman"])
def test_a_directory_without_an_underscore_has_no_trailing_dot(directory):
    # It used to give "pkg.", hence modelid="pkg..NetRadiation".
    assert package_from_directory(directory) == directory


# --- one conversion builds one package -------------------------------------

def test_files_agreeing_are_accepted_whatever_the_spelling(tmp_path):
    files = _source(tmp_path, **{
        "one.f90": "!  * Package: STICS.ET\n",
        "two.f90": "!  * ModelID: STICS.ET\n",
        "three.f90": "no annotation\n"})
    assert declared_package(files, "ignored") == "STICS.ET"


def test_files_disagreeing_are_refused(tmp_path):
    files = _source(tmp_path, **{
        "penman.f90": "!  * Package: STICS.ET\n",
        "pt.f90": "!  * ModelID: STICS.ETX\n"})
    with pytest.raises(error.Error) as raised:
        declared_package(files, "ignored")
    message = str(raised.value)
    assert "declares 2 packages" in message
    # The two values and the files that carry them, so the author can act.
    for fragment in ("STICS.ET", "STICS.ETX", "penman.f90", "pt.f90"):
        assert fragment in message


def test_the_refusal_does_not_depend_on_file_order(tmp_path):
    """The merged-text search returned whichever came first on disk."""
    files = _source(tmp_path, **{
        "z.f90": "!  * Package: A\n", "a.f90": "!  * Package: B\n"})
    with pytest.raises(error.Error):
        declared_package(files, "ignored")
    with pytest.raises(error.Error):
        declared_package(dict(reversed(list(files.items()))), "ignored")


def test_file_package_reads_one_file(tmp_path):
    assert file_package("!  * Package: A.B\n") == "A.B"
    assert file_package("!  * ModelID: A.B\n") == "A.B"
    assert file_package("nothing\n") is None
