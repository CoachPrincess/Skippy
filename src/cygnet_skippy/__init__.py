"""Cygnet : Skippy

GSWA Cygnets are tools for Harmonising geoscience datasets. Skippy harmonises downhole petrophysical logging data.
"""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("cygnet_skippy")
except PackageNotFoundError:
    # package is not installed
    pass


from cygnet_skippy.core import Cygnet, CygnetDataSelection


__all__ = ["Cygnet", "CygnetDataSelection"]
