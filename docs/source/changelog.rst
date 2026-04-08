Changelog
=========

All notable changes to this project will be documented in this file.
The format is based on `Keep a Changelog <https://keepachangelog.com/en/1.1.0/>`_,
and this project adheres to `Semantic Versioning <https://semver.org/spec/v2.0.0.html>`_.


v0.4.1 (2026-04-07)
--------------------

**Fixed**
    - Resolved Sphinx build issues for readthedocs.

v0.4.0 (2026-04-02)
--------------------

**Added**
    - Automate packaging and release.
    - Properly release across GitHub, PyPi, and ReadtheDocs.

**Changed**
    - Update documentation.

v0.3.0 (2026-01-15)
--------------------

**Added**
    - Add DEPTH conversion between ft and m.
    - Search filename if WELL is missing.
    - Check if units can safely be overwritten by standard units.

**Changed**
    - Move ZONE from ~Other comment to a ~Well item.
    - Improve some type hinting.
    - Improve log messages, saving, reliability.

**Fixed**
    - Use gswa_atratus rather than gdt.
    - Fix various bugs.
