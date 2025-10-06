Skippy - Downhole Petrophysical Logging Harmonisation
=====================================================

*A Python library for harmonising downhole petrophysical logging data*

Scope
-----

Skippy is aimed at geoscience data stakeholders who manage petrophysical logging databases, and are undertaking data harmonisation efforts.

Overview
--------

Skippy is a petrophysical consolidation tool developed by the Geological Survey 
of Western Australia (GSWA). As a "Cygnet" (GSWA's term for geoscience data 
harmonisation tools), Skippy processes and standardises logging data from various 
operators into consistent formats, units, and metadata structures

Petrophysical logs (typically in .LAS files) records downhole measurements of rock properties. These data are collected, for example, by a drill rig boring a drillhole, and an instrument being lowered through the rock. The instrument may record parameters such as temperature, and measurements the reveal the density or electrical properties of the rock. Large amounts of metadata are also recorded, such as the location, time, and company performing the investigation. Like most geoscience data, these records are messy, with inadequate or incorrect information as well as variable naming conventions. Skippy exists to impose order on these data, by asserting a number of rules defined in a Subject Matter Expert configuration file.

Key features
------------

- Sequential processing pipeline with comprehensive logging
- Integration with WAPIMS (Western Australian Petroleum and Geothermal Information Management System)
- Automated curve harmonisation and unit conversion
- Deviation survey calculations using wellpathpy
- Support for multiple LAS file formats and operators


The Expert Config
-----------------

Skippy is developed closely with an petrophysical logging SME, and is designed to be adaptable to new configurations in other scientific contexts or in response to new data governance input.

The expert config captures the rules to assert on the las file contents.

These include:

- Which information to include in Well, Version, and Parameter sections.
- The preferred mnemonics to use for these items.
- The preferred descriptions for these mnemonics.
- What data may be used from the original file to fulfil the desired items.

Data Access
-----------

WAPIMS (Western Australian Petroleum and Geothermal Information Management System) is the relevant database for GSWA data.

Captured Domain Knowledge
-------------------------

Logging operators encode domain specific understanding of the tools and operations in the naming conventions of the meta-data and column titles. Skippy incorporates this expert knowledge for accurate harmonisation:

- **Resistivity and conductivity** are reciprocal properties. Most data is captured in resistivity (measured in OHMM), but conductivity (traditionally measured in Siemens) may have units noted as MMHO (reciprocal of OHMM).
- **Depth References**: Measured depth (MD) is preferred over True Vertical Depth (TVD). True Vertical Depth (TVD) can be calculated from deviation surveys


License and Acknowledgements
----------------------------

This project utilises `lasio <https://pypi.org/project/lasio/>`_ for document parsing and `wellpathpy <https://pypi.org/project/wellpathpy/>`_ to compute deviation paths respectively. It does so without modification to the above packages in any way.

The code developed and distributed in this project is licensed under **Apache 2.0** (as specified in pyproject.toml). Documentation, media, and data are licensed under CC-BY-4.0.

**Copyright:** Geological Survey of Western Australia