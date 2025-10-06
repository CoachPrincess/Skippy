Configuration
=============

Overview
--------

Skippy uses a configuration-driven approach where expert domain knowledge and processing parameters are externalized to JSON configuration files. This design allows for easy customization without code changes. If you need a refresher on the domain concepts that underpin these files, start with :doc:`background`.

Configuration Files
-------------------

Skippy uses two types of configuration files:

**Expert Domain Configuration:**

- ``configs/skippy_expert_config.json`` - Core harmonisation rules (curve aliases, parameter aliases, units, descriptions)

**Database Configurations:**

- ``configs/gdt_wapims_view_wells.json`` - Well parameter lookup (Step 1)
- ``configs/gdt_wapims_survey.json`` - Deviation survey data (Step 5)
- ``configs/gdt_wapims_metadata.json`` - Reserved for future use (not used)
- ``configs/gdt_geodata_config.json`` - Legacy template (not used)

.. note::
   For external users without WAPIMS access, see :ref:`config-non-wapims` for alternative data sources.

.. _config-non-wapims:

Non-WAPIMS Environments
-----------------------

External users can run Skippy without WAPIMS by providing alternative data sources:

**Option 1: Local Database**

Point ``sqlalchemy.url`` in config files to a local SQL Server or SQLite instance. Only columns in ``mnemonics`` need to be populated.

**Option 2: Pre-loaded DataFrames**

Load your own pandas DataFrames with the required schema:

.. code-block:: python

   import pandas as pd

   # Load data from CSV or other sources
   params_df = pd.read_csv("local_params.csv")
   survey_df = pd.read_csv("local_survey.csv")

   # Pass to Process
   process = cygnet.Process(
       "Skippy",
       input_=Path("data/well.las"),
       expert_config=config,
       database_df=params_df,  # Must have: WELL, UWI, COMP, FLD, LATI, LONG, etc.
       survey_df=survey_df,    # Must have: BoreholeId, MD, Inclination, Azimuth
   )

**Required Columns:**

- **Parameters**: ``WELL``, ``UWI``, ``COMP``, ``FLD``, ``LOC``, ``PROV``, ``STAT``, ``DATE``, ``UBI``, ``BOREHOLE``, ``LATI``, ``LONG``, ``EGL``, ``WDEP``, ``PD``, ``GDAT``, ``TD``, ``DepthReferenceAboveDatum``
- **Survey**: ``BoreholeId``, ``MD``, ``Inclination``, ``Azimuth`` (optional: ``TVD``, ``Latitude``, ``Longitude``)

**Without Database Data:**

- Step 1 (HarmoniseParams) requires ``database_df`` - passing ``None`` will fail
- Step 5 (DeSurvey) requires ``survey_df`` - without it, Step 6 will also fail
- Either provide minimal DataFrames or remove dependent steps

Expert Configuration
--------------------

``configs/skippy_expert_config.json`` contains domain-specific rules::

   {
       "metric_distance": true,
       "Sections": {
           "Version": ["VERS", "WRAP", "DLM"],
           "Well": ["STRT", "STOP", "STEP", "NULL", "COMP", "WELL", "FLD", "LOC", ...],
           "Parameter": ["EDF", "EKB", "ERT", "EGL", "DATUM", "WDEP", "PD", ...],
           "Curve_alias": {
               "DEPTH": ["DEPT", "DEPTH", "TDEP", "T DEPTH", "TDPTH", "TOT DEPTH", ...],
               "BS": ["BS"],
               "GR": ["EHGR", "EHGR_STGC", "HGR", "ECGR", "CGR", "GR", ...],
               "CAL": ["HCAL", "HCAL_ADT", "CALI", "CALIPER", "CAL", "CALL", ...],
               "DTC": ["DTBC", "DTCO", "DT-P", "DTCC", "DTC", "CLSS", ...],
               "DTS": ["DTSH", "DTSM", "DTS", "DT-S", "DTSD", ...],
               "DENS": ["HROM", "RHOM", "DNC", "RHOC", "RHOB", "DENS", ...],
               ...
           }
       },
       "Param_alias": {
           "TDD": ["TDD", "TDD1", "ADD", "DD", "DRIL"],
           "BHT": ["BHT", "BHT1", "MRT", "TMAX", "XTP", "BLT", ...],
           "RM": ["RM", "RMS", "ARM", "RMUD", "DFR", ...],
           "CDD": ["CDD","CDD1","CSGD","CBD","CBD1","CBD2", ...],
           "CDL": ["CDL","CDL1","CSGL","CBL","CBL1","CSGL", ...],
           ...
       },
       "Units": {
           "DEPTH": "m",
           "CAL": "in",
           "DENS": "g/c3",
           "DCOR": "g/c3",
           "DTC": "us/ft",
           ...
       },
       "Descriptions": {
           "DEPTH": "Depth",
           "CAL": "Caliper",
           "DENS": "Density",
           ...
       }
   }

**Key Sections:**

- **Sections.Curve_alias**: Maps alternative curve names to standard names (first entry is canonical)
- **Param_alias**: Parameter name mappings
- **Units**: Standard units for each curve
- **Descriptions**: Human-readable descriptions

See :doc:`expert_config_reference` for complete mnemonic lists.

Database Configurations
-----------------------

Database configs use the geo_digital_tools framework with SQLAlchemy:

**Well Parameters** (``gdt_wapims_view_wells.json``)::

   {
       "sqlalchemy": {
           "sqlalchemy.url": "mssql+pyodbc://?driver=ODBC+Driver+17+for+SQL+Server",
           "sqlalchemy.echo": "False"
       },
       "statement_configs": {
           "selection": {
               "Table1": ["COMP_name", "WELL_name", "FLD_name", "UWI_name", "UBI_name", ...],
               "Table2": ["TD_name"]
           },
           "mnemonics": {
               "Table1": {
                   "COMP_name": "COMP",
                   "WELL_name": "WELL",
                   "FLD_name": "FLD",
                   "UWI_name": "UWI",
                   "UBI_name": "UBI",
                   ...
               },
               "Table2": {
                   "TD_name": "TD"
               }
           }
       }
   }

**Survey Data** (``gdt_wapims_survey.json``)::

   {
       "sqlalchemy": {
           "sqlalchemy.url": "mssql+pyodbc://?driver=ODBC+Driver+17+for+SQL+Server",
           "sqlalchemy.echo": "False"
       },
       "statement_configs": {
           "selection": {
               "DeviationSurveyPoint": ["MD", "TVD", "Azimuth", "Inclination", "Latitude", "Longitude"],
               "DeviationSurvey": ["BoreholeId"]
           },
           "joins": [...],
           "aliases": {
               "DeviationSurvey": "s",
               "DeviationSurveyPoint": "p"
           }
       }
   }

.. tip::
   Test your database connection with ``cygnet_skippy.steps.common.load_wapims_data()`` to verify SQLAlchemy settings.

.. _config-id-lookup:

Database ID Conversion
----------------------

The ``id_lookup`` mechanism in Step 1 converts database ID values to readable codes.

**DATUM Parameter:**

WAPIMS ``DepthReferenceId`` values are converted to:

- ``1`` → ``EDF`` (Drill Floor)
- ``2`` → ``EKB`` (Kelly Bushing)
- ``3`` → ``ERT`` (Rotary Table)

Step 1 uses the ``DATUM`` value to populate the corresponding elevation reference (EDF, EKB, or ERT) from ``DepthReferenceAboveDatum``.

.. note::
   The lookup table is currently hardcoded in ``harmonise_params.py``. Future versions may externalize this to the expert config.

Configuration Reference
-----------------------

.. list-table:: Configuration usage by step
   :header-rows: 1
   :widths: 15 35 50

   * - Step
     - Configuration
     - Purpose
   * - Step 0
     - ``skippy_expert_config.json``
     - Initial validation
   * - Step 1
     - ``gdt_wapims_view_wells.json``, expert config (Param_alias, Units)
     - Query WAPIMS, convert IDs, harmonize parameters
   * - Step 2
     - Expert config (Curve_alias, Descriptions)
     - Harmonize curve metadata
   * - Step 3
     - Expert config (Curve_alias)
     - Merge duplicate curves
   * - Step 4
     - Well header (LATI, LONG)
     - Calculate UTM coordinates
   * - Step 5
     - ``gdt_wapims_survey.json``, DATUM parameter
     - Retrieve survey, calculate wellpath
   * - Step 6
     - Output directory
     - Write to SQLite

.. list-table:: Expert configuration fields
   :header-rows: 1
   :widths: 20 30 50

   * - Field
     - Type
     - Purpose
   * - ``metric_distance``
     - boolean
     - Reserved for future use
   * - ``Sections.Version``
     - array
     - Version header mnemonics
   * - ``Sections.Well``
     - array
     - Well header mnemonics
   * - ``Sections.Parameter``
     - array
     - Parameter mnemonics (includes DATUM)
   * - ``Sections.Curve_alias``
     - object
     - Curve name mappings (first = canonical)
   * - ``Param_alias``
     - object
     - Parameter name mappings
   * - ``Units``
     - object
     - Standard units
   * - ``Descriptions``
     - object
     - Human-readable descriptions

Working with Configuration
--------------------------

**Loading Configuration:**

.. code-block:: python

   import json
   from pathlib import Path

   with open("configs/skippy_expert_config.json") as f:
       config = json.load(f)

   # Access curve aliases
   curve_aliases = config["Sections"]["Curve_alias"]
   gr_aliases = curve_aliases["GR"]  # ["EHGR", "HGR", ...]

   # Access parameter aliases
   param_aliases = config["Param_alias"]
   tdd_aliases = param_aliases["TDD"]  # ["TDD", "TDD1", ...]

**Key Points:**

- Curve aliases: ``config["Sections"]["Curve_alias"]["GR"]``
- Parameter aliases: ``config["Param_alias"]["TDD"]``
- Alias lists are ordered by preference (first = canonical)
- Required sections: ``Sections``, ``Param_alias``, ``Units``

For detailed mnemonic definitions, see :doc:`expert_config_reference`.
