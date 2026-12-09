"""Public contract for Crop2ML source languages and platforms."""

from dataclasses import dataclass
from importlib import import_module

from pycropml import packagemetadata
from pycropml.transpiler.logger import get_logger


@dataclass(frozen=True)
class SourcePlatform:
    """Describe a source adapter that converts a component to Crop2ML."""

    name: str
    module: str
    runner: str

    def __post_init__(self):
        for attribute in ("name", "module", "runner"):
            if not getattr(self, attribute):
                raise ValueError(f"SourcePlatform.{attribute} must not be empty")

    def load_adapter(self):
        """Load the registered component-to-Crop2ML conversion function."""
        return getattr(import_module(self.module), self.runner)

    def convert(self, component, output, encoders=None,
                license_name=packagemetadata.DEFAULT_LICENSE):
        """Convert *component* into a Crop2ML package under *output*.

        The package's metadata.xml and LICENSE are written here, once, after
        the adapter has run, rather than in each of the adapters: whatever the
        source platform, the package that comes out holds the authors and the
        model id the metadata needs, so they are read back from it. No adapter
        has to know about package metadata, and a new one gets it for free.
        """
        result = self.load_adapter()(component, output)
        logger = get_logger("metadata")
        identity = packagemetadata.describe_package(output)
        if identity is None:
            logger.warning(
                "%s holds no Crop2ML file, so no metadata.xml was written: "
                "the %s conversion produced no package", output, self.name)
            return result
        name, authors, institution, version = identity
        packagemetadata.write_package_metadata(
            output, name, authors=authors, institution=institution,
            version=version, license_name=license_name, encoders=encoders,
            logger=logger)
        return result
