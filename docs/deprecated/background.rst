Background Overview (Deprecated)
===================

This chapter groups Skippy's background material in one place. It summarises how LAS files are structured, why petrophysical measurements vary between vendors, and how the expert configuration standardises datasets during processing.

LAS File Essentials
-------------------

Skippy works with Log ASCII Standard (LAS) files, primarily LAS 2.0:

* Mandatory sections: ``~Version``, ``~Well``, ``~Curve``, ``~A`` (ASCII log data)
* Optional but commonly used: ``~Parameter``, ``~Other``
* Each metadata entry contains a mnemonic, optional unit, value, and description
* ``lasio`` handles parsing/writing while Skippy reshapes mnemonics and units

Common pitfalls include inconsistent delimiters, vendor-specific mnemonics, and logs captured with incomplete depth coverage. See :doc:`LAS_file_structure` for full examples of section layouts and data issues.

Petrophysical Background
------------------------

Legacy logging vendors use different curve names, units, and ranges. Skippy standardises to a core set of canonical curves:

* **Gamma ray (GR)** - natural radioactivity, typically 0-200 API
* **Caliper (CAL)** - borehole diameter, usually 6-20 inches
* **Bulk density (DENS)** - g/cm³ formation density estimate
* **Neutron porosity (NEUT)** - porosity proxy measured in PU or %
* **Resistivity suite (RESD1/RESD2/RESM/RESS)** - deep to shallow resistivity
* **Spectral gamma (POTA/THOR/URAN)** - elemental abundance indicators

Additional context, including standard ranges and alias lists, is preserved in :doc:`petrophysical_background` for readers who need a deeper refresher.

Domain Knowledge & Harmonisation Rules
--------------------------------------

The expert configuration translates industry knowledge into JSON. It defines:

* Preferred header ordering for well and parameter sections
* Ranked curve alias groups used by ``HarmoniseCurves`` and ``MergeCurves``
* Parameter alias groups used by ``HarmoniseParams`` for database lookups
* Canonical units and descriptions injected into harmonised LAS files

The canonical alias lists live in ``configs/skippy_expert_config.json``; see :doc:`expert_config_reference` for the full breakdown. The :doc:`domain_knowledge` page provides narrative examples of vendor variations and why each alias group exists.

Quality and Troubleshooting
---------------------------

Skippy enforces quality gates to catch common logging issues:

* Configuration-based curve validation (recognizes standard curve types)
* Metadata consistency checks (UWI, coordinates, depth references)
* Unit conversion helpers for resistivity/conductivity mismatches
* Deviation survey processing to calculate spatial coordinates (TVD, X/Y/Z)
* Exception logging for manual review when issues are detected

For practical debugging guidance see :doc:`troubleshooting`.

Related Reading
---------------

For more detailed information on these topics:

* :doc:`LAS_file_structure` - Detailed breakdown of LAS 2.0 sections and common data pathologies
* :doc:`petrophysical_background` - Extended primer on petrophysical logging concepts and workflows
* :doc:`domain_knowledge` - Full narrative of vendor variations and harmonisation rules encoded in Skippy

These documents are optional reading for users who want to understand the domain knowledge behind Skippy's configuration.
