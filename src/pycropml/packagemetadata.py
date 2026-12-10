# -*- coding: utf-8 -*-
"""Creation and upkeep of a Crop2ML package's ``metadata.xml`` and ``LICENSE``.

``metadata.xml`` is the file a consumer reads to learn what a package offers,
including which languages and platforms it was transformed to. Nothing used to
write or update it, so in practice it was filled in once by hand and then
drifted away from the package it describes.

Two entry points:

``write_package_metadata``
    called when a package is created, writes a skeleton and the licence text,
    and never touches files that already exist.

``record_transformation``
    called at the end of each target generation, adds that target to
    ``<Languages>`` or ``<Platforms>`` when it is not already there.

The emitted document satisfies ``package.dtd`` by construction. The element
order inside ``<Package>`` is the one the DTD imposes, and the transformation
sections are order free since the 2026 revision of the DTD, so a target can be
appended as it is generated.
"""

import re
from pathlib import Path
from xml.etree import ElementTree

__all__ = [
    "Encoder",
    "parse_encoders",
    "read_encoders_file",
    "DEFAULT_ENCODERS_FILE",
    "available_licenses",
    "describe_package",
    "write_package_metadata",
    "record_transformation",
]


from pycropml.modelunit import model_package

METADATA_FILENAME = "metadata.xml"
LICENSE_FILENAME = "LICENSE"
DEFAULT_LICENSE = "CeCILL-C"
CROP2ML_VERSION = "1.0.0"

#: Read when ``--encoders`` is not given, so the information is stated once.
DEFAULT_ENCODERS_FILE = Path.home() / ".crop2ml" / "encoders"

_LICENSE_DIRECTORY = Path(__file__).parent / "licenses"

_DOCTYPE = (
    '<!DOCTYPE Package PUBLIC " " '
    '"https://raw.githubusercontent.com/AgriculturalModelExchangeInitiative'
    '/crop2ml/master/package.dtd">'
)


class Encoder:
    """One person who encoded the package, as ``<Encoders>`` describes them."""

    __slots__ = ("name", "institution", "email")

    def __init__(self, name, institution="", email=""):
        self.name = name.strip()
        self.institution = institution.strip()
        self.email = email.strip()

    def __repr__(self):
        return f"Encoder({self.name!r}, {self.institution!r}, {self.email!r})"

    def __eq__(self, other):
        if not isinstance(other, Encoder):
            return NotImplemented
        return (self.name, self.institution, self.email) == (
            other.name, other.institution, other.email)


def parse_encoders(values):
    """Build encoders from ``name|institution|email`` strings.

    The pipe separates the fields because an institution commonly contains a
    comma, and the DTD already uses the comma to separate several people inside
    one field. Institution and email are optional.
    """
    encoders = []
    for value in values or []:
        if not value or not value.strip():
            continue
        fields = [field.strip() for field in value.split("|")]
        if not fields[0]:
            raise ValueError(
                f"encoder {value!r} has no name; expected "
                "'name|institution|email'"
            )
        fields += [""] * (3 - len(fields))
        encoders.append(Encoder(fields[0], fields[1], fields[2]))
    return encoders


def read_encoders_file(path=None):
    """Read encoders from *path*, one ``name|institution|email`` per line.

    A missing file is not an error: the package is then written with an empty
    ``<Encoders>`` name, which the author fills in. Writing a wrong name would
    be worse than writing none.
    """
    path = Path(path) if path is not None else DEFAULT_ENCODERS_FILE
    if not path.is_file():
        return []
    lines = [
        line for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    ]
    return parse_encoders(lines)


def available_licenses():
    """Names of the licence texts shipped with PyCropML."""
    if not _LICENSE_DIRECTORY.is_dir():
        return []
    return sorted(path.stem for path in _LICENSE_DIRECTORY.glob("*.txt"))


def _license_text(name):
    path = _LICENSE_DIRECTORY / f"{name}.txt"
    if not path.is_file():
        return None
    return path.read_text(encoding="utf-8")


def describe_package(package):
    """Read a package's identity from the Crop2ML files it contains.

    Returns ``(package_name, authors, institution, version)``, or None when the
    directory holds no readable Crop2ML file. None means "this is not a package
    yet", which is how a conversion that produced nothing avoids acquiring
    metadata that would describe an empty directory.

    Reading this back from ``crop2ml/`` rather than asking the source adapter
    for it is what lets every adapter benefit without being modified: whatever
    wrote the package wrote these fields too.

    The composition is preferred over a unit because it describes the package
    as a whole. The package name comes from ``modelunit.model_package``: the
    document's ``package`` attribute when it states one, and otherwise the
    model id minus its last segment, so ``STICS.ET.Penman.SticsPenman`` still
    names the package ``STICS.ET.Penman``.
    """
    directory = Path(package) / "crop2ml"
    candidates = sorted(directory.glob("composition*.xml")) \
        or sorted(directory.glob("unit.*.xml"))
    for candidate in candidates:
        try:
            root = ElementTree.parse(candidate).getroot()
        except (ElementTree.ParseError, OSError):
            continue
        name = model_package(
            root.get("id") or root.get("modelid") or "", root.get("package"))
        description = root.find("Description")
        return (
            name or Path(package).name,
            _text(description, "Authors"),
            _text(description, "Institution"),
            root.get("version") or "1.0",
        )
    return None


def _text(parent, tag):
    if parent is None:
        return ""
    element = parent.find(tag)
    return (element.text or "").strip() if element is not None else ""


def _escape(text):
    """Escape *text* for XML character data and attribute values."""
    if text is None:
        return ""
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _joined(encoders, attribute):
    """Join one field of every encoder with commas, as the DTD prescribes."""
    return ", ".join(getattr(encoder, attribute) for encoder in encoders
                     if getattr(encoder, attribute))


def _metadata_document(package_name, version, license_name, authors,
                       institution, encoders, source_repository,
                       part_of_larger_model, type_of_model, doi):
    """Render a ``metadata.xml`` that validates against ``package.dtd``."""
    encoders = list(encoders or [])
    encoder_block = [
        f"        <FirstAndLastName>{_escape(_joined(encoders, 'name'))}"
        "</FirstAndLastName>"
    ]
    encoder_institutions = _joined(encoders, "institution")
    if encoder_institutions:
        encoder_block.append(
            f"        <Institution>{_escape(encoder_institutions)}</Institution>")
    encoder_emails = _joined(encoders, "email")
    if encoder_emails:
        encoder_block.append(
            f"        <Email>{_escape(encoder_emails)}</Email>")

    is_part = "Yes" if part_of_larger_model else "No"
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        _DOCTYPE,
        f'<Package name="{_escape(package_name)}" '
        f'version="{_escape(version)}" '
        f'license="{_escape(license_name)}" '
        f'crop2mlVersion="{_escape(CROP2ML_VERSION)}">',
        "    <Authors>",
        f"        <FirstAndLastName>{_escape(authors)}</FirstAndLastName>",
        f"        <Institution>{_escape(institution)}</Institution>",
        "    </Authors>",
        "    <Encoders>",
        *encoder_block,
        "    </Encoders>",
        "    <Features>",
        f'        <TypeOfModel type="{_escape(type_of_model)}"/>',
        f'        <IsPartOfLargerModel YesOrNo="{is_part}" '
        f'name="{_escape(part_of_larger_model)}"/>',
        '        <ValidatedWithCropMStudio YesOrNo="No"/>',
        f'        <SourceRepository src="{_escape(source_repository)}"/>',
        "    </Features>",
        '    <Transformation path="/src">',
        "        <Languages></Languages>",
        "        <Platforms></Platforms>",
        "    </Transformation>",
    ]
    if doi:
        lines.append(f"    <DOI>{_escape(doi)}</DOI>")
    lines.append("</Package>")
    return "\n".join(lines) + "\n"


def write_package_metadata(package, package_name, authors="", institution="",
                           version="1.0", license_name=DEFAULT_LICENSE,
                           encoders=None, source_repository="",
                           part_of_larger_model="", type_of_model="Modular",
                           doi="", logger=None):
    """Write ``metadata.xml`` and ``LICENSE`` under *package* if they are absent.

    Returns the paths actually written. Existing files are left untouched: a
    package's licence and provenance are the author's statement, and a
    regeneration must not overwrite them.
    """
    package = Path(package)
    written = []

    metadata_path = package / METADATA_FILENAME
    if not metadata_path.exists():
        metadata_path.write_text(
            _metadata_document(
                package_name, version, license_name, authors, institution,
                encoders, source_repository, part_of_larger_model,
                type_of_model, doi),
            encoding="utf-8")
        written.append(metadata_path)

    license_path = package / LICENSE_FILENAME
    if not license_path.exists():
        text = _license_text(license_name)
        if text is None:
            if logger is not None:
                logger.warning(
                    "No licence text shipped for %r, so %s was not written. "
                    "Available: %s", license_name, license_path,
                    ", ".join(available_licenses()) or "none")
        else:
            license_path.write_text(text, encoding="utf-8")
            written.append(license_path)

    for path in written:
        if logger is not None:
            logger.info("Wrote %s", path)
    return written


def _section_pattern(section):
    return re.compile(
        r"(?P<open><%s\s*>)(?P<body>.*?)(?P<close></%s\s*>)" % (section, section),
        re.DOTALL,
    )


def record_transformation(package, name, section, logger=None):
    """Add ``<name/>`` to *section* of *package*'s ``metadata.xml``.

    Does nothing when the file does not exist, which is what makes this safe to
    call on every generation: a package without metadata stays without one
    rather than acquiring a half-guessed file behind the author's back.

    Returns True when the file was modified.
    """
    if not name or section not in ("Languages", "Platforms"):
        return False

    metadata_path = Path(package) / METADATA_FILENAME
    if not metadata_path.is_file():
        return False

    text = metadata_path.read_text(encoding="utf-8")

    # Self-closed form, as written by _metadata_document's siblings or by hand.
    text = re.sub(r"<%s\s*/>" % section, "<%s></%s>" % (section, section), text)

    match = _section_pattern(section).search(text)
    if match is None:
        if logger is not None:
            logger.warning(
                "%s has no <%s> element, so %r was not recorded",
                metadata_path, section, name)
        return False

    body = match.group("body")
    if re.search(r"<%s\s*/?>" % re.escape(name), body):
        return False

    indent = "            "
    new_body = body.rstrip()
    if new_body and not new_body.endswith("\n"):
        new_body += "\n"
    elif not new_body:
        new_body = "\n"
    new_body += f"{indent}<{name}/>\n        "

    start, end = match.span("body")
    metadata_path.write_text(text[:start] + new_body + text[end:],
                             encoding="utf-8")
    if logger is not None:
        logger.info("Recorded transformation %r in %s", name, metadata_path)
    return True
