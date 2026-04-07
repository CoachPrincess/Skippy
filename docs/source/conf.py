"""Configuration file for the Sphinx documentation builder.

This file contains the configuration for building documentation for the Skippy
petrophysical consolidation tool.
"""

import importlib.metadata
import os
import sys

# Add the source path to sys.path
sys.path.insert(0, os.path.abspath("../../src"))

# Project information
project = "Skippy"
copyright = "2026, Geoscience Data Integrations Team - GSWA"
author = "Geoscience Data Integrations Team - GSWA"

try:
    release = importlib.metadata.version("gswa_skippy")
except importlib.metadata.PackageNotFoundError:
    release = "unknown"
print(f"Sphinx release version: {release}")

# General configuration
extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.autosummary",
    "sphinx.ext.napoleon",
    "sphinx.ext.viewcode",
    "sphinx.ext.intersphinx",
    "sphinx.ext.todo",
    "sphinx.ext.githubpages",
    "sphinx_autodoc_typehints",
    "sphinx_copybutton",
    "myst_parser",
]

source_suffix = {
    ".rst": "restructuredtext",
    ".md": "markdown",
}

# MyST parser configuration
myst_enable_extensions = [
    "colon_fence",
    "deflist",
    "linkify",
    "replacements",
    "smartquotes",
]

# Enable markdown heading anchors for proper navigation
myst_heading_anchors = 3

# Enable automatic TOC generation from headings
myst_title_to_header = True

# Add any paths that contain templates here, relative to this directory.
templates_path = ["_templates"]

# List of patterns, relative to source directory, that match files and directories to ignore when looking for source files.
exclude_patterns = ["deprecated*"]

# HTML output options
html_theme = "sphinx_rtd_theme"
html_static_path = ["_static"]
html_css_files = ["css/dmpe.css"]

# Autodoc settings
autosummary_generate = True
autodoc_default_options = {
    "members": True,
    "member-order": "bysource",
    "special-members": "__init__",
    "undoc-members": True,
    "exclude-members": "__weakref__",
}

# Mock imports for autodoc because gswa_atratus has an f-string syntax error
autodoc_mock_imports = ["gswa_atratus"]

# Todo extension settings
todo_include_todos = True

# Intersphinx mapping
# intersphinx_mapping = {
#     "python": ("https://docs.python.org/3", None),
#     "pandas": ("https://pandas.pydata.org/docs/", None),
#     "numpy": ("https://numpy.org/doc/stable/", None),
#     "lasio": ("https://lasio.readthedocs.io/en/latest/", None),
#     "wellpathpy": ("https://wellpathpy.readthedocs.io/en/latest/", None),
# }
