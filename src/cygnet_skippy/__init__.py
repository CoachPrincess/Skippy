"""Cygnet: Skippy.

GSWA Cygnets are tools for Harmonising geoscience datasets. Skippy harmonises downhole petrophysical logging data.
"""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("cygnet_skippy")
except PackageNotFoundError:
    # package is not installed
    pass

from cygnet_skippy.processing_steps.curve_merging import MergeCurves
from cygnet_skippy.processing_steps.las_formatting import SafeReadLas
from cygnet_skippy.processing_steps.metadata_correction import MetaDataCorrection
from cygnet_skippy.processing_steps.desurvey import DeSurvey
from cygnet_skippy.processing_steps.database_write import WritetoDatabase

__all__ = ["SafeReadLas", "MetaDataCorrection", "MergeCurves","DeSurvey","WritetoDatabase"]
