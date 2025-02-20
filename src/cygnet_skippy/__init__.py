"""The Skippy Cygnet.

GSWA Cygnets are tools for Harmonising geoscience datasets.
Skippy harmonises downhole petrophysical logging data.
"""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("cygnet_skippy")
except PackageNotFoundError:
    pass

from cygnet_skippy.processing_steps.harmonise_curves import HarmoniseCurves
from cygnet_skippy.processing_steps.harmonise_params import HarmoniseParams
from cygnet_skippy.processing_steps.las_formatting import SafeReadLas
from cygnet_skippy.processing_steps.merge_curves import MergeCurves

__all__ = [
    "HarmoniseCurves",
    "HarmoniseParams",
    "SafeReadLas",
    "MergeCurves",
]
