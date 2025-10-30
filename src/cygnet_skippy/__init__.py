"""The Skippy Cygnet.

GSWA Cygnets are tools for Harmonising geoscience datasets.
Skippy harmonises downhole petrophysical logging data.
"""

# ``importlib.metadata`` keeps version discovery in sync with project metadata.
# Using it at import time ensures ``skippy.__version__`` reflects the installed
# package build without hard-coding values.
from importlib.metadata import PackageNotFoundError, version

from typing import Final, Tuple

try:
    __version__ = version("skippy")
except PackageNotFoundError:
    # ``version()`` raises when the package metadata is unavailable (e.g. during
    # local development before installation). Expose a placeholder to avoid
    # attribute errors for consumers expecting ``__version__``.
    __version__ = "0.0.0"


from cygnet_skippy.steps.database_write import WritetoDatabase
from cygnet_skippy.steps.desurvey import DeSurvey
from cygnet_skippy.steps.harmonise_curves import HarmoniseCurves
from cygnet_skippy.steps.harmonise_params import HarmoniseParams
from cygnet_skippy.steps.las_formatting import SafeReadLas
from cygnet_skippy.steps.merge_curves import MergeCurves
from cygnet_skippy.steps.convert_units import ConvertUnits

# Public API - Processing steps exported for use in Skippy pipeline
__all__: Tuple[str, ...] = (
    "HarmoniseCurves",
    "HarmoniseParams",
    "SafeReadLas",
    "MergeCurves",
    "DeSurvey",
    "WritetoDatabase",
    "ConvertUnits",
)
