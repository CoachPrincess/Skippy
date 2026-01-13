"""The Skippy Cygnet.

GSWA Cygnets are tools for Harmonising geoscience datasets.
Skippy harmonises downhole petrophysical logging data.
"""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("gswa_skippy")
except PackageNotFoundError:
    __version__ = "0.0.0"


from .steps.convert_units import ConvertUnits
from .steps.database_write import WritetoDatabase
from .steps.desurvey import DeSurvey
from .steps.harmonise_curves import HarmoniseCurves
from .steps.harmonise_params import HarmoniseParams
from .steps.las_formatting import SafeReadLas
from .steps.merge_curves import MergeCurves

__all__ = (
    "ConvertUnits",
    "WritetoDatabase",
    "DeSurvey",
    "HarmoniseCurves",
    "HarmoniseParams",
    "SafeReadLas",
    "MergeCurves",
)
