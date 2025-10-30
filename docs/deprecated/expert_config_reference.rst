Expert Configuration Reference
==============================

The Skippy pipeline loads ``configs/skippy_expert_config.json`` to drive parameter harmonisation, curve name standardisation, and unit/description normalisation. This reference lists the canonical mnemonics, key aliases, and special processing rules so editors can update the configuration confidently.

For conceptual overview see :doc:`configuration`. For complete alias lists see the source JSON file at ``configs/skippy_expert_config.json``.


Configuration File Location
---------------------------

**Path**: ``configs/skippy_expert_config.json``

This file contains all expert domain knowledge used by the harmonisation pipeline. The examples below show representative aliases - the full configuration contains hundreds of aliases per curve type.


Sections part
-------------

Version Section
^^^^^^^^^^^^^^^

These mnemonics appear in the LAS ``~Version`` header and control file parsing behavior. They are processed by ``prepare_headers`` along with Well and Parameter sections.

- ``VERS`` - LAS format version (preserved from input, e.g. 2.0, 3.0)
- ``WRAP`` - Wrap mode flag (preserved from input, ``YES``/``NO``)
- ``DLM`` - Data delimiter (standardised to ``SPACE`` for consistency)

Well Section
^^^^^^^^^^^^

Standard well header keys ordered as they should appear in the output LAS file. Values are populated by ``populate_values`` using source priority: (1) database matches, (2) original LAS headers, (3) parameter alias lookups.

- ``STRT`` - Start depth of log (typically metres)
- ``STOP`` - End depth of log
- ``STEP`` - Depth increment between samples
- ``NULL`` - Null value flag used in the data section
- ``COMP`` - Operating company
- ``WELL`` - Well name
- ``FLD`` - Field or prospect name
- ``LOC`` - Location description (e.g. basin)
- ``PROV`` - Province or regional descriptor
- ``CNTY`` - County (typically left blank)
- ``STAT`` - State or territory
- ``CTRY`` - Country (typically left blank)
- ``SRVC`` - Logging service company
- ``DATE`` - Logging or completion date
- ``API`` - API well identifier (typically left blank)
- ``UWI`` - Unique well identifier
- ``UBI`` - Unique borehole identifier
- ``BOREHOLE`` - Borehole/wellbore name
- ``LATI`` - Surface latitude (decimal degrees)
- ``LONG`` - Surface longitude (decimal degrees)
- ``XCOORD`` - Projected easting (calculated later by ``ConvertUnits``)
- ``YCOORD`` - Projected northing (calculated later by ``ConvertUnits``)
- ``SRVR`` - Service run identifier
- ``DMF`` - Drilling measurement datum reference
- ``LMF`` - Logging measurement datum reference
- ``CS`` - Casing size or configuration
- ``CDD`` - Drilling casing depth
- ``CDL`` - Logging casing depth
- ``TDD`` - Total drilled depth
- ``TD`` - Total logged depth

Parameter Section
^^^^^^^^^^^^^^^^^

Operational parameters and environmental conditions.  Ordering matches the desired LAS output.  Many values share the same aliases as database column names.

Elevation Reference Parameters
""""""""""""""""""""""""""""""


- ``EDF`` - Derrick floor elevation
- ``EKB`` - Kelly bushing elevation
- ``ERT`` - Rotary table elevation
- ``EGL`` - Ground level elevation
- ``DATUM`` - Logging datum reference (EDF/EKB/ERT code)

.. note::
   **DATUM Parameter**: Undergoes automatic ID-to-code conversion (database values 1→EDF, 2→EKB, 3→ERT) and is critical for elevation calculations in Step 5 (DeSurvey). See :ref:`Database ID Conversion (id_lookup) <config-id-lookup>` in :doc:`configuration` for full details.

Location & Datum Parameters
"""""""""""""""""""""""""""

- ``WDEP`` - Water depth at well location
- ``PD`` - Elevation datum (e.g. Australian Height Datum)
- ``GDAT`` - Coordinate reference system identifier

Temperature & Time Parameters
"""""""""""""""""""""""""""""

- ``SHT`` - Surface hole temperature
- ``BHT`` - Bottom-hole temperature
- ``TLAB`` - Tool at bottom time
- ``TCS`` - Time after circulating

Drilling Fluid Properties
"""""""""""""""""""""""""

**Mud Resistivity**:

- ``RM`` - Mud resistivity at surface
- ``RMT`` - Temperature for mud resistivity measurement
- ``MSS`` - Mud sample source
- ``RMB`` - Mud resistivity at bottom-hole temperature

**Mud Filtrate Resistivity**:

- ``RMF`` - Mud filtrate resistivity
- ``RMFT`` - Temperature for mud filtrate resistivity
- ``MFSS`` - Mud filtrate sample source
- ``RMFB`` - Mud filtrate resistivity at bottom-hole temperature

**Mud Cake Resistivity**:

- ``RMC`` - Mud cake resistivity
- ``RMCT`` - Temperature for mud cake resistivity
- ``MCSS`` - Mud cake sample source
- ``RMCB`` - Mud cake resistivity at bottom-hole temperature

**Fluid Properties**:

- ``DFT`` - Drilling fluid type
- ``DFD`` - Drilling fluid density
- ``BSAL`` - Brine or mud salinity
- ``DFV`` - Drilling fluid viscosity
- ``PH`` - Fluid pH
- ``DF`` - Drilling fluid fluid-loss measurement

Curve Alias Groups
^^^^^^^^^^^^^^^^^^

``Sections.Curve_alias`` maps canonical curve names (dictionary keys) to lists of alternate mnemonics that may appear in source LAS files. Skippy harmonises all aliases to their canonical name using the first matching alias in each list.

.. note::
   The full configuration contains hundreds of aliases per curve type. The examples below show representative aliases only. For complete lists see ``configs/skippy_expert_config.json``.


Alias Priority Order
""""""""""""""""""""

The ``Curve_alias`` configuration uses a dictionary structure:

- **Dictionary key**: Canonical mnemonic (output name, e.g. ``GR``, ``DENS``)
- **Dictionary value**: List of acceptable aliases ranked by preference

**Priority determines processing:**

1. **Step 2 (HarmoniseCurves)**: Keeps highest-ranked alias, deletes lower-ranked duplicates
2. **Step 3 (MergeCurves)**: Merges indexed variants (e.g., ``GR``, ``GR:1``, ``GR:2``)

For complete merge logic details, see :doc:`domain_knowledge`.

Standard Curves with Example Aliases
"""""""""""""""""""""""""""""""""""""
.. list-table:: Canonical curves and key aliases
   :header-rows: 1
   :widths: 15 20 15 50

   * - Canonical
     - Measurement
     - Standard Unit
     - Example Aliases (first 5 of many)
   * - ``DEPTH``
     - Measured depth index
     - m
     - ``DEPT``, ``DEPTH``, ``TDEP``, ``T DEPTH``, ``TDPTH``
   * - ``GR``
     - Gamma ray
     - gapi
     - ``EHGR``, ``EHGR_STGC``, ``EHGR_EDTC``, ``HGR``, ``ECGR`` (156 total aliases)
   * - ``CAL``
     - Caliper
     - in
     - ``HCAL``, ``HCAL_ADT``, ``HCALI``, ``HCALX``, ``HCALY`` (106 total aliases)
   * - ``DENS``
     - Bulk density
     - g/c3
     - ``HROM``, ``RHOM``, ``DNC``, ``RHOC``, ``ZDNC`` (116 total aliases)
   * - ``NEUT``
     - Neutron porosity
     - v/v
     - ``HALC``, ``CNC``, ``CNCS``, ``APLC``, ``FPLC`` (68 total aliases)
   * - ``DTC``
     - Compressional slowness
     - us/ft
     - ``DTBC``, ``DTCO``, ``DT-P``, ``DTCC``, ``BARS_AV_DTC`` (93 total aliases)
   * - ``DTS``
     - Shear slowness
     - us/ft
     - ``DTSH``, ``DTSM``, ``DT0S``, ``DTS``, ``DT-S`` (75 total aliases)
   * - ``PE``
     - Photoelectric factor
     - B/E
     - ``HLEF``, ``HPEA``, ``LPE_HR``, ``HPEF``, ``PEF_SLDT_HR`` (50 total aliases)
   * - ``DCOR``
     - Density correction
     - g/c3
     - ``DRHO_SLDT_HR``, ``HBDC``, ``HDRH``, ``SLDCHD``, ``SLDCHP`` (81 total aliases)
   * - ``SP``
     - Spontaneous potential
     - mV
     - ``SPA_SC``, ``SP_SC``, ``SPDS``, ``SPC``, ``SP`` (62 total aliases)
   * - ``RESD1``
     - Deep resistivity (primary)
     - ohmm
     - ``HART``, ``RT``, ``RT_ARC``, ``RT_HRLT``, ``RTER`` (140 total aliases)
   * - ``RESD2``
     - Deep resistivity (secondary)
     - ohmm
     - ``IDVR``, ``IDER``, ``ILD``, ``AFLRD``, ``AFRD`` (52 total aliases)
   * - ``RESM``
     - Medium resistivity
     - ohmm
     - ``IMVB``, ``IMEB``, ``IMBC``, ``IMVR``, ``IMER`` (120 total aliases)
   * - ``RESS``
     - Shallow resistivity
     - ohmm
     - ``HRLS``, ``RXOI``, ``RXOT``, ``RXO``, ``RXO_ARC`` (162 total aliases)
   * - ``POTA``
     - Potassium
     - %
     - ``HFK``, ``POTA``, ``K``, ``GRPO``, ``POTA_RT`` (13 total aliases)
   * - ``THOR``
     - Thorium
     - ppm
     - ``GRTH``, ``TAPI``, ``THOF``, ``HTHO``, ``TH`` (13 total aliases)
   * - ``URAN``
     - Uranium
     - ppm
     - ``GRUR``, ``UAPI``, ``HURA``, ``U``, ``URAN`` (10 total aliases)
   * - ``DPOR``
     - Density porosity
     - v/v
     - ``DPH8``, ``DPHI_SLDT_HR``, ``HPHN``, ``HDPH``, ``HDPO`` (54 total aliases)
   * - ``SPOR``
     - Sonic porosity
     - v/v
     - ``PHIL``, ``PHIS``, ``SPHI``, ``SPOR``, ``PORA`` (16 total aliases)
   * - ``BS``
     - Bit size
     - in
     - ``BS`` (standard field, no common aliases)

.. note::
   Some standard curves like ``BS`` (Bit Size) have minimal or no aliases because they use consistent naming across all operators. These are included in the configuration for completeness and to ensure proper unit/description assignment.

Special Depth Unit Curves
"""""""""""""""""""""""""

.. list-table:: Depth unit markers
   :header-rows: 1
   :widths: 15 35 50

   * - Canonical
     - Purpose
     - Aliases
   * - ``M``
     - Metric depth annotation
     - ``M``, ``m``, ``METER``, ``MET``, ``METERS``, ``METRE``, ``METRES``, ``meter``, ``meters``, ``metre``, ``metres``
   * - ``F``
     - Imperial depth annotation
     - ``F``, ``f``, ``FT``, ``ft``, ``FEET``, ``feet``

.. note::
   These depth unit marker curves are rarely present but preserved when found for provenance tracking. They lack entries in the ``Units`` and ``Descriptions`` configuration sections, which is acceptable since they serve as metadata markers, rather than data curves.


Updating Alias Lists
""""""""""""""""""""

When adding new aliases to ``skippy_expert_config.json``:

1. Insert based on priority (preferred aliases near top)
2. Update ``Units`` and ``Descriptions`` if adding new canonical curves
3. Test with representative LAS files

Parameter Alias Part
--------------------

``Param_alias`` maps canonical parameter names to lists of alternative names found in LAS files or database columns. Used by Step 1 (HarmoniseParams) during ``populate_values`` to find parameter values when the canonical name is missing.

.. _all-parameter-aliases:

All Parameter Aliases with Descriptions and Units
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

.. list-table:: All parameter aliases with descriptions and units
   :header-rows: 1
   :widths: 15 35 15 35

   * - Parameter
     - Description
     - Unit
     - Example Aliases (first 5)
   * - ``TDD``
     - Total depth driller
     - m
     - ``TDD``, ``TDD1``, ``TDD2``, ``TDD3``, ``TDD4`` (10 total)
   * - ``CDD``
     - Casing depth driller
     - m
     - ``CDD``, ``CDD1``, ``CSGD``, ``CBD``, ``CBD1`` (18 total)
   * - ``CDL``
     - Casing depth logger
     - m
     - ``CDL``, ``CDL1``, ``CSGL``, ``CBL``, ``CBL1`` (8 total)
   * - ``DMF``
     - Drilling measured from
     - (none)
     - ``DMF``, ``MP``, ``DDRF``, ``DERF``
   * - ``LMF``
     - Log measured from
     - (none)
     - ``LMF``, ``DREF``, ``LOG``, ``LOTD``, ``SRDS`` (8 total)
   * - ``CS``
     - Casing size
     - in
     - ``CS``, ``CS1``, ``CS2``, ``CS3``, ``CS4`` (15 total)
   * - ``SRVC``
     - Service company
     - (none)
     - ``SRVC``, ``LCC``, ``LCNM``, ``OPER``
   * - ``SRVR``
     - Services run
     - (none)
     - ``SRVR``, ``LSRV``
   * - ``BHT``
     - Maximum recorded temperature
     - degC
     - ``BHT``, ``BHT1``, ``BHT2``, ``BHT3``, ``BHT4`` (21 total)
   * - ``RM``
     - Mud resistivity
     - ohmm
     - ``RM``, ``RMS``, ``ARM``, ``RMUD``, ``RMS2`` (14 total)
   * - ``RMT``
     - Rm temperature
     - degC
     - ``RMT``, ``RMT1``, ``AMST``, ``MST``, ``TRM`` (14 total)
   * - ``RMF``
     - Mud filtrate resistivity
     - ohmm
     - ``RMF``, ``RMFS``, ``ARF``, ``RMF2``, ``RMF3`` (10 total)
   * - ``RMFT``
     - Rmf temperature
     - degC
     - ``RMFT``, ``RMFT1``, ``AFT``, ``AFT1``, ``MFST`` (11 total)
   * - ``RMC``
     - Mudcake resistivity
     - ohmm
     - ``RMC``, ``RMCS``, ``ARC``, ``RMCT``, ``RMC2`` (10 total)
   * - ``RMCT``
     - Rmc temperature
     - degC
     - ``RMCT``, ``RMCT1``, ``MCST``, ``ACT``, ``TRMC`` (7 total)
   * - ``MSS``
     - Mud sample source
     - (none)
     - ``MSS``, ``MUDS``, ``SAMP``
   * - ``MFSS``
     - Mud filtrate sample source
     - (none)
     - ``MFSS``, ``RMFS1``, ``SOUR``, ``SRMF``
   * - ``MCSS``
     - Mudcake sample source
     - (none)
     - ``MCSS``, ``MCSR``, ``MCSS``, ``SOUR``, ``SRMC``
   * - ``RMB``
     - Mud resistivity @BHT
     - ohmm
     - ``RMB``, ``ARB``, ``RMMT``, ``RMB2``, ``RMB3`` (11 total)
   * - ``RMCB``
     - Mudcake resistivity @BHT
     - ohmm
     - ``RMCB``, ``ACB``
   * - ``DFT``
     - Drilling fluid type
     - (none)
     - ``DFT``, ``FLUID_TYP``, ``ADFT``, ``DFT1``, ``MUD`` (21 total)
   * - ``DFD``
     - Drilling fluid density
     - UNKNOWN
     - ``DFD``, ``DFLD``, ``MUDD``, ``ADE``, ``DFDV1`` (18 total)
   * - ``BSAL``
     - Salinity
     - UNKNOWN
     - ``BSAL``, ``BH_SALIN``, ``DFS``, ``MH00``, ``MH01`` (13 total)
   * - ``DFV``
     - Drilling fluid viscosity
     - UNKNOWN
     - ``DFV``, ``AV``, ``MUDV``, ``DFDV1``, ``MF00`` (16 total)
   * - ``PH``
     - pH
     - (none)
     - ``PH``, ``DFPH``, ``DFPL1``, ``APH``, ``FPH`` (15 total)
   * - ``DF``
     - Drilling fluid loss
     - UNKNOWN
     - ``DF``, ``DFL``, ``MM00``, ``MM01``, ``MM02`` (10 total)
   * - ``TCS``
     - Time since circulation
     - UNKNOWN
     - ``TCS``, ``TCS1``
   * - ``TLAB``
     - Time logger on bottom
     - UNKNOWN
     - ``TLAB``, ``TLOB1``
   * - ``SHT``
     - Surface temperature
     - degC
     - ``SHT``, ``STEM``, ``MEAN_SUR``, ``ST``
   * - ``APD``
     - (none)
     - (none)
     - ``APD``
   * - ``EPD``
     - (none)
     - (none)
     - ``EPD``, ``PDAM``, ``PD``, ``PDAT``, ``PDEV`` (6 total)
   * - ``BS``
     - Bitsize
     - in
     - ``BS``, ``BS1``, ``BS2``, ``BS3``, ``BS4`` (19 total)
   * - ``RTMS``
     - (none)
     - (none)
     - ``RTMS``, ``SRDR``
   * - ``EDF``
     - Drill floor elevation above permanent datum
     - m
     - ``EDF``
   * - ``EGL``
     - Ground level elevation above permanent datum
     - m
     - ``EGL``, ``BAP``, ``GL``, ``SRDG``
   * - ``EKB``
     - Kelly bushing elevation above permanent datum
     - m
     - ``EKB``, ``KB``, ``RKB``
   * - ``DAT``
     - (none)
     - (none)
     - ``DAT``, ``DATU``
   * - ``TD``
     - Total depth logger
     - m
     - ``TD``, ``TDL``, ``TDL1``, ``TDL2``, ``TDL3`` (18 total)
   * - ``RMBT``
     - (none)
     - (none)
     - ``RMBT``, ``RMBT1``, ``ARX``
   * - ``AFB``
     - (none)
     - (none)
     - ``AFB``, ``RMFB``
   * - ``AFX``
     - (none)
     - (none)
     - ``AFX``
   * - ``PDAT``
     - (none)
     - (none)
     - ``PDAT``, ``PD``, ``PERM DAT``, ``GDAT``, ``HZCS`` (6 total)
   * - ``ACX``
     - (none)
     - (none)
     - ``ACX``
   * - ``ERT``
     - Rotary table elevation above permanent datum
     - m
     - ``ERT``
   * - ``RUN``
     - (none)
     - (none)
     - ``RUN``, ``RUN-NUMBER``, ``RRN1``, ``RNID``
   * - ``RUN1``
     - (none)
     - (none)
     - ``RUN1``, ``LRU1``, ``RA01``
   * - ``RUN2``
     - (none)
     - (none)
     - ``RUN2``, ``LRU2``, ``RA02``
   * - ``RUN3``
     - (none)
     - (none)
     - ``RUN3``, ``LRU3``, ``RA03``
   * - ``RUN4``
     - (none)
     - (none)
     - ``RUN4``, ``LRU4``, ``RA04``
   * - ``STRD``
     - (none)
     - (none)
     - ``STRD``, ``BLI``, ``SDEP``, ``FR``, ``BLI1`` (11 total)
   * - ``ELEV``
     - (none)
     - (none)
     - ``ELEV``, ``ELZ``, ``EREF``, ``ELV``, ``EEL``
   * - ``WDMS``
     - (none)
     - (none)
     - ``WDMS``, ``WD``, ``EWD``, ``WL``
   * - ``WTYP``
     - (none)
     - (none)
     - ``WTYP``
   * - ``TLI``
     - (none)
     - (none)
     - ``TLI``, ``TLI2``, ``TLI3``, ``TLI4``, ``DEPTHLS``
   * - ``A1T1``
     - (none)
     - (none)
     - ``A1T1``, ``A1T2``, ``A1T3``, ``NTCO``
   * - ``BARI``
     - (none)
     - (none)
     - ``BARI``
   * - ``BSCO``
     - (none)
     - (none)
     - ``BSCO``, ``FSCO``
   * - ``CCCO``
     - (none)
     - (none)
     - ``CCCO``
   * - ``CORR_GR``
     - (none)
     - (none)
     - ``CORR_GR``, ``HSCO``
   * - ``CORR_INV``
     - (none)
     - (none)
     - ``CORR_INV``, ``CORR_LLD``, ``CORR_LLS``, ``CORR_MLL``, ``DBOK``
   * - ``DHC``
     - (none)
     - (none)
     - ``DHC``
   * - ``DNSO``
     - (none)
     - (none)
     - ``DNSO``, ``GRSO``, ``SOFF``
   * - ``MCCO``
     - (none)
     - (none)
     - ``MCCO``
   * - ``MDTP``
     - (none)
     - (none)
     - ``MDTP``, ``MWCO``
   * - ``MCOR``
     - (none)
     - (none)
     - ``MCOR``
   * - ``SOCN``
     - (none)
     - (none)
     - ``SOCN``, ``SOCO``
   * - ``SCORR``
     - (none)
     - (none)
     - ``SCORR``
   * - ``MATR``
     - (none)
     - (none)
     - ``MATR``
   * - ``CORR_POTA``
     - (none)
     - (none)
     - ``CORR_POTA``
   * - ``PTCO``
     - (none)
     - (none)
     - ``PTCO``

.. note::
   Parameters marked with ``(none)`` in the Description or Unit columns do not have corresponding entries in the ``Descriptions`` or ``Units`` sections of the configuration file. These parameters may be legacy fields or operator-specific extensions that are preserved during harmonisation but not actively used in output.

Units and Descriptions Part
---------------------------

``Units`` and ``Descriptions`` provide the canonical unit strings and human-readable labels applied during harmonisation.

Unit Standards
^^^^^^^^^^^^^^

The ``Units`` section defines standard measurement units for each parameter and curve. Units must be consistent with industry conventions and the LAS 2.0 specification.

**Standard unit formats by measurement type:**

.. list-table::
   :header-rows: 1
   :widths: 25 25 50

   * - Measurement Type
     - Standard Unit
     - Parameters Using This Unit
   * - Depth / Distance
     - ``m``
     - DEPTH, TVD, TVDSS, YLOC, XLOC, NORTHING, EASTING, STRT, STOP, STEP, XCOORD, YCOORD, CDD, CDL, TDD, TD, EDF, EKB, ERT, EGL, WDEP (21 total)
   * - Diameter / Size
     - ``in``
     - CAL, BS, CS (3 total)
   * - Bulk Density
     - ``g/c3``
     - DENS, DCOR (2 total)
   * - Acoustic Slowness
     - ``us/ft``
     - DTC, DTS (2 total)
   * - Gamma Ray
     - ``gapi``
     - GR (1 total)
   * - Porosity
     - ``v/v``
     - NEUT, SPOR, DPOR (3 total)
   * - Resistivity
     - ``ohmm``
     - RESD, RESD1, RESD2, RESM, RESS, RM, RMB, RMF, RMFB, RMC, RMCB (11 total)
   * - Spontaneous Potential
     - ``mV``
     - SP (1 total)
   * - Photoelectric Effect
     - ``B/E``
     - PE (1 total)
   * - Spectral: Potassium
     - ``%``
     - POTA (1 total)
   * - Spectral: Th/U
     - ``ppm``
     - THOR, URAN (2 total)
   * - Angles
     - ``deg``
     - INC, AZI, LATI, LONG (4 total)
   * - Temperature
     - ``degC``
     - SHT, BHT, RMT, RMFT, RMCT (5 total)
   * - Unknown/Variable
     - ``UNKNOWN``
     - TLAB, TCS, DFD, BSAL, DFV, DF (6 total - fluid properties with variable units)
   * - Text/Categorical
     - ``(none)``
     - DMF, LMF, SRVC, SRVR, MSS, MFSS, MCSS, DFT, PH, and 32 other metadata/legacy parameters

**Unit conversion behavior:**

- Step 4 (ConvertUnits) applies unit conversions based on the ``metric_distance`` flag
- Imperial depth units (ft) are converted to metres if ``metric_distance: true``
- Acoustic slowness and caliper remain in imperial units (industry standard)
- Missing or ``UNKNOWN`` units are preserved as-is but flagged in logs


Description Guidelines
^^^^^^^^^^^^^^^^^^^^^^

The ``Descriptions`` section provides human-readable labels for LAS file headers and database outputs.

For the complete list of parameter descriptions, see the :ref:`All Parameter Aliases table <all-parameter-aliases>` above.

**Style requirements:**

- **Length**: 2-5 words maximum
- **Capitalization**: Title case (e.g., "Gamma Ray", "Bulk Density")
- **Abbreviations**: Avoid unless industry-standard (e.g., "pH")
- **Vendor neutrality**: Do not reference specific logging tools

**Usage:**

- Descriptions appear in ``~Curve`` and ``~Parameter`` sections of output LAS files
- Used as column headers in database writes
- Should be consistent across all wells in a project


Further Reading
---------------

**Related documentation:**

- :doc:`configuration` - How configuration files are loaded and used
- :doc:`domain_knowledge` - Geological context and industry standards
- :doc:`basic_usage` - Examples showing configuration in action
- :doc:`troubleshooting` - Debugging configuration-related errors
- :doc:`architecture` - Processing pipeline steps that use this configuration
