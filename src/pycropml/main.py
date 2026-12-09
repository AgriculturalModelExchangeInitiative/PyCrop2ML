# -*- coding: utf-8 -*-
"""
Created on Tue Mar 19 22:59:23 2019

@author: pradal
"""
# coding: utf8

from __future__ import absolute_import
from __future__ import print_function

from optparse import OptionParser

from pathlib import Path

from pycropml.cyml import transpile_file, transpile_package, transpile_component

from pycropml import error as pycropml_error
from pycropml import packagemetadata
from pycropml.transpiler.logger import configure_logging, get_logger
from pycropml.transpiler.source_registry import SOURCES
from pycropml.transpiler.target_registry import available_targets


def _validate_platforms(parser, requested, supported, kind):
    """Validate and deduplicate source or target names from the command line."""
    unknown = [name for name in requested if name not in supported]
    if unknown:
        available = ", ".join(sorted(supported))
        parser.error(
            f"{unknown[0]} is not a supported {kind}. "
            f"Supported {kind}s: {available}"
        )
    return list(dict.fromkeys(requested))


def main():
    supported_targets = available_targets()
    targets = ", ".join(supported_targets)
    sources = ", ".join(SOURCES)
    usage = f"""Usage:
    %prog -f FILE TARGET [TARGET ...]
    %prog -p PACKAGE TARGET [TARGET ...]
    %prog -c COMPONENT OUTPUT SOURCE [SOURCE ...]
    %prog PACKAGE TARGET [TARGET ...]

Translate a CyML file or Crop2ML package to a target, or convert an existing
platform component into a Crop2ML package.

Available targets: {targets}
Available sources: {sources}

"""

    parser = OptionParser(usage=usage)

    parser.add_option("-f", "--file", dest="file", metavar="FILE",
                      help="cyml source code FILE to transpile")
    parser.add_option("-p", "--package", dest="package",
                      help="package directory containing a crop2ml directory with algorithms.")
    parser.add_option("-c", "--component", dest="component",
                      help="framework model component directory")
    parser.add_option("-l", "--languages", dest="languages", action="append",
                      metavar="NAME",
                      help="source or target name; may be repeated")
    parser.add_option("--log-level", dest="log_level", default="WARNING",
                      help="Logging level: DEBUG, INFO, WARNING, ERROR, CRITICAL (default: WARNING)")
    licenses = ", ".join(packagemetadata.available_licenses()) or "none shipped"
    parser.add_option("--encoders", dest="encoders", action="append",
                      metavar="'NAME|INSTITUTION|EMAIL'",
                      help="person who encoded the package, for the <Encoders> "
                           "element of metadata.xml; may be repeated. QUOTE the "
                           "whole value, since the shell reads an unquoted | as "
                           "a pipe: --encoders 'A. Author|Institute|a@b.org'. "
                           "Read from "
                           f"{packagemetadata.DEFAULT_ENCODERS_FILE} when omitted")
    parser.add_option("--encoders-file", dest="encoders_file", metavar="FILE",
                      help="file holding one NAME|INSTITUTION|EMAIL per line, "
                           "used instead of --encoders")
    parser.add_option("--license", dest="license_name",
                      default=packagemetadata.DEFAULT_LICENSE, metavar="NAME",
                      help="licence of a package created with --component "
                           f"(default: {packagemetadata.DEFAULT_LICENSE}; "
                           f"texts shipped: {licenses})")

    (opts, args) = parser.parse_args()
    configure_logging(opts.log_level)
    cli_logger = get_logger('cli')
    cli_logger.debug('CLI started with args=%s options=%s', args, opts)

    selected_modes = [opts.file, opts.package, opts.component]
    if sum(value is not None for value in selected_modes) > 1:
        parser.error("use only one of --file, --package, or --component")

    positional = list(args)
    if opts.file is not None:
        sourcef = opts.file
    elif opts.package is not None:
        sourcef = opts.package
    elif opts.component is not None:
        sourcef = opts.component
    else:
        if not positional:
            parser.print_usage()
            return
        sourcef = positional.pop(0)

    sourcef = Path(sourcef)
    if not sourcef.exists():
        if opts.component is not None:
            source_kind = "Component directory"
        elif opts.file is not None:
            source_kind = "CyML file"
        else:
            source_kind = "Package path"
        parser.error(f"{source_kind} does not exist: {sourcef}")

    if opts.component is not None:
        if not positional:
            parser.error("an output package is required with --component")
        newpackage = positional.pop(0)
        supported = SOURCES
        kind = "source"
    else:
        newpackage = None
        supported = supported_targets
        kind = "target"

    requested = list(opts.languages or []) + positional
    langs = _validate_platforms(parser, requested, supported, kind)

    if not langs:
        parser.error(f"No {kind} has been specified")

    if opts.component is not None:
        if opts.encoders and opts.encoders_file:
            parser.error("use only one of --encoders and --encoders-file")
        try:
            if opts.encoders:
                encoders = packagemetadata.parse_encoders(opts.encoders)
            else:
                encoders = packagemetadata.read_encoders_file(opts.encoders_file)
        except (ValueError, OSError) as error:
            parser.error(str(error))
        if not encoders:
            cli_logger.warning(
                'No encoder given, so <Encoders> will be left empty in '
                'metadata.xml. Use --encoders "Name|Institution|Email" or '
                'write %s', packagemetadata.DEFAULT_ENCODERS_FILE)
        for language in langs:
            cli_logger.info('Converting %s source component %s', language, sourcef)
            try:
                transpile_component(sourcef, newpackage, language,
                                    encoders=encoders,
                                    license_name=opts.license_name)
            except pycropml_error.Error as reason:
                # What the source says is wrong is the author's to fix, so it
                # is reported as the other input errors are, not as a traceback.
                parser.error(str(reason))
    elif sourcef.is_file():
        # translate from cyml code
        if sourcef.suffix.lower() != ".pyx":
            parser.error("Source code %s is not a CyML file (.pyx extension)" % sourcef)

        for language in langs:
            cli_logger.info('Transpiling file %s to %s', sourcef, language)
            transpile_file(sourcef, language)
    else:
        for language in langs:
            cli_logger.info('Transpiling package %s to %s', sourcef, language)
            transpile_package(sourcef, language)


if __name__ == '__main__':
    main()
