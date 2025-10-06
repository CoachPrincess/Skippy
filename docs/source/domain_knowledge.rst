Domain Knowledge
================

.. note::
   Highlights from this page are summarised in :doc:`background`. Keep reading here for the detailed domain knowledge encoded in the expert configuration.

.. important::
   This document describes **conceptual domain knowledge** and general principles. Specific alias mappings may vary:

   - Operator naming conventions evolve over time and tool generations
   - Complete alias lists contain hundreds of variations per curve type
   - For exact mappings used by Skippy, see :doc:`expert_config_reference` and the source code

This section captures the expert domain knowledge encoded in Skippy for harmonising petrophysical logging data.

Logging Industry Context
------------------------

- Service companies ship tools with unique mnemonic conventions (e.g. Schlumberger ``ILD`` vs Halliburton ``RT`` for deep resistivity).
- Units and metadata labels vary across tool generations, making raw LAS files difficult to reconcile.
- These variations drive the alias dictionaries and unit mappings encoded in ``skippy_expert_config.json`` (full lists appear in :doc:`expert_config_reference`).

Curve Standardisation
---------------------

Standard Curve Names
^^^^^^^^^^^^^^^^^^^^

Skippy harmonises curve mnemonics based on industry conventions. For detailed measurement principles and physical interpretation, see :doc:`petrophysical_background`.

.. list-table:: Standard Curves and Key Aliases
   :header-rows: 1
   :widths: 15 35 20 30

   * - Standard
     - Primary Aliases
     - Units
     - Used By
   * - **CAL**
     - CALI, CALIPER, C1, C2
     - in, mm
     - All operators
   * - **DENS**
     - RHOB, DENSITY, RHOZ
     - g/c3
     - Schlumberger (RHOB), Others
   * - **NEUT**
     - NPHI, NEUTRON, PHIN
     - v/v, %
     - Schlumberger (NPHI), Others
   * - **GR**
     - GAMMA_RAY, GAMM, GRAV
     - gapi
     - All operators
   * - **RESD1**
     - HART, RT, RT_ARC (142 total)
     - ohm·m
     - Halliburton (RT, HART), Various
   * - **RESD2**
     - ILD, IDVR, IDER, AFLRD
     - ohm·m
     - Schlumberger (ILD - deep induction)
   * - **RESM**
     - IMVB, IMEB, ILM, RILM
     - ohm·m
     - Schlumberger (ILM), Various
   * - **RESS**
     - ILS, R_SHALLOW
     - ohm·m
     - Schlumberger (ILS)
   * - **SP**
     - SPONTANEOUS_POTENTIAL
     - mV
     - All operators
   * - **PE**
     - PEF, PHOTOELECTRIC
     - B/E
     - All operators
   * - **DTC**
     - DTCO, AC, ACOUSTIC, DT
     - us/ft
     - All operators
   * - **DTS**
     - DTSM, SHEAR_TIME
     - us/ft
     - All operators
   * - **POTA**
     - K, POTASSIUM, KTH
     - %
     - Spectral tools
   * - **THOR**
     - TH, THORIUM, THO
     - ppm
     - Spectral tools
   * - **URAN**
     - U, URANIUM, URA
     - ppm
     - Spectral tools

For complete alias lists (e.g., 142 aliases for RESD1 alone), see :doc:`expert_config_reference`.

Unit Conversions and Standards
------------------------------

Resistivity vs Conductivity
^^^^^^^^^^^^^^^^^^^^^^^^^^^^

- Resistivity and conductivity are reciprocals (``conductivity = 1 / resistivity``).
- Field data may arrive in ``MMHO`` (millimho) or ``SIEMENS`` (S/m); Skippy converts these to ohm·m using the reciprocal relationship.

Depth Reference Systems
^^^^^^^^^^^^^^^^^^^^^^^

**Measured Depth (MD)**: Actual distance along the wellbore, preferred reference for logging data

**True Vertical Depth (TVD)**: Vertical distance from surface, calculated using deviation surveys

Skippy prioritizes MD for data consistency but calculates TVD using deviation surveys when available.

Quality Control Approach
------------------------

Configuration-Based Validation
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Skippy relies on the expert configuration to define valid curve types and their aliases, rather than using hardcoded physical range validation. Quality control is achieved through:

**Curve Type Recognition**:
  - Expert configuration defines recognized curve mnemonics via ``Curve_alias`` mappings
  - Unrecognized curves (not in config) are logged for review and potential removal
  - Standard units are applied from the ``Units`` configuration section

**Metadata Consistency**:
  - Well identifiers (UWI) validated against WAPIMS database
  - Coordinate conversion from latitude/longitude to UTM (XCOORD/YCOORD)
  - Depth reference consistency checks (MD preferred over TVD)

**Processing Validation**:
  - LAS file structure validation (required sections present)
  - Curve index validation for deviation surveys (MD, INC, AZI)
  - Exception logging for manual review when processing fails

Curve Merging Logic
^^^^^^^^^^^^^^^^^^^

When multiple indexed curves exist for the same measurement type (e.g., GR, GR:1, GR:2):

1. **Priority Order**:
   - If canonical name exists (e.g., ``GR``), use it directly
   - If only indexed variants exist (e.g., ``GR:1``, ``GR:2``), merge them using the first as base
2. **Gap Filling**: Missing values (nulls) in the base curve are filled from subsequent indexed curves using pandas ``combine_first()``
3. **Result**: A single consolidated curve per alias with maximum data coverage

This simple merging approach prioritizes data completeness over complex quality metrics.

Geological & Configuration Context
----------------------------------

- **Porosity interpretation** pairs neutron and density responses; the resistivity suite (deep vs shallow) and SP indicate fluid saturation and invaded zones.
- **Alias priority** follows industry-standard mnemonics first, then common aliases, operator-specific names, and legacy labels (full tables in :doc:`expert_config_reference`).
- **Regional focus**: Western Australian sedimentary basins (Carnarvon, Perth, Browse) with depths often exceeding 6 km; Skippy encodes local datum and naming practices accordingly.

Standards & Best Practices
--------------------------

**LAS 2.0 Conventions**:
  - Mandatory sections (VERSION, WELL, CURVE, ASCII)
  - Null value ``-999.25`` (industry standard)
  - Curve definitions format: ``MNEM.UNIT VALUE : DESCRIPTION``
  - See :doc:`LAS_file_structure` for complete format details

**Metadata Standards**:
  - UWI nomenclature for well identification
  - ISO 8601 date formats (YYYY-MM-DD)
  - Preservation of original mnemonics in descriptions for provenance

**Processing Practice**:
  - Document processing steps in LAS file headers
  - Log automated quality checks for manual review
  - Maintain consistent output precision and curve ordering

This domain knowledge evolves as industry standards and operator feedback highlight new alias patterns or unit conventions.
