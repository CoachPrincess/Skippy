Configuration
=============

Skippy uses a configuration-driven approach where subject matter expert rules are captured in JSON configuration files.
This design allows for easy customisation of the harmonisation approach, without needing to work with the code.

.. warning:: 
  Throughout this project, an *alias* refers to another measure of the same petrophysical property, determined by the SME's requirements.
  Exactness is not guaranteed.

Skippy uses two types of configuration files:

**Subject Matter Expert Configuration (Provided):**

- ``configs/skippy_expert_config.json`` - Core harmonisation rules, see :ref:`sme_config`.
- Captures the **Expert Knowledge** to apply to the LAS file, including:

   * Metadata items and ordering
   * Standard units and descriptions 
   * Curve and parameter controls
   * Other application controls, such as metric or imperial units (Not yet implemented)

.. tip::
  The file provided at https://github.com/Geological-Survey-of-Western-Australia/Skippy/tree/v1.0.0/configs/sme_config.json can be adjusted to suit other data harmonisation needs.

**Database Configurations (Optional):**

For users with petrophysical database access in addition to their LAS files, see :ref:`config_db` for a full guide.

- ``configs/database_well_metadata.json`` - Well parameter lookup.
- ``configs/database_survey_data.json`` - Deviation survey data.  

.. _sme_config:

SME Configuration
-----------------

``configs/skippy_expert_config.json`` contains the domain-specific rules to apply to each LAS file.
Because it is a JSON document, it is important to ensure valid syntax when editing the file.
Using an IDE such as VS Code can help here.

**Config keys:**

- **program_settings**: Input/output paths and other program configuration.
- **Sections**: Define the mnemonics used and their order for each section.

  - **Version**: Define which mnemonics to include in ~Version.
  - **Well**: Define which mnemonics to include in ~Well.
  - **Parameter**: Define which mnemonics to include in ~Parameter.
  - **Curve_alias**: Define which mnemonics to include in ~Curves, AND the "aliased" mnemonics that can be used to populate the them.

- **Param_alias**: Define which "aliased" mnemonics can be used to populate the canonical mnemonics specified in Sections["Parameter"].
- **Units**: Define the preferred units for each configured mnemonic.
- **Descriptions**:  Define the preferred descrition for each configured mnemonic. Note the original mnemonic, unit and description will be stored in the final output description.

.. note:: 
  - The config specifies a standard set of mnemonics to include in the ~V, ~W, ~P sections of the LAS files. Those that cannot be populated are dropped.

  - In the ~C section, the data are more variable. Curves that directly match the top level curve or are an alias (e.g. `EHGR` and `BGCGHC` are both an alias of `GR`), will be merged in the output and named `GR`. See :ref:`curvemergeing` for further details on Curve handling.

.. warning:: 
  Curves with mnemonics that are not present in the SME configuration will be removed from the harmonised LAS file.

.. See :doc:`expert_config_reference` for complete mnemonic lists.

An example SME config is as follows. Top level *Curve_alias* and *Param_alias* keys are the SME configured mnemonic, which will be used in output LAS files.
List items for each *_alias* are the configured *aliases* and will be renamed accordingly.
For example, ``GR`` has the aliases ``[EHGR, EHGR_STGC, ... GR]``. 
Repeating the preferred alias in the list of mnemonic aliases ensures correct behaviour.

.. code-block:: json 

  {
      "metric_distance": true,
      "Sections": {
          "Version": ["VERS", "WRAP", "DLM"],
          "Well": ["STRT", "STOP", "STEP", "NULL", "COMP", "WELL", "FLD", "LOC"],
          "Parameter": ["EDF", "EKB", "ERT", "EGL", "DATUM", "WDEP", "PD"],
          "Curve_alias": {
              "DEPTH": ["DEPT", "DEPTH", "TDEP", "T DEPTH", "TDPTH", "TOT DEPTH"],
              "BS": ["BS"],
              "GR": ["EHGR", "EHGR_STGC", "HGR", "ECGR", "CGR", "GR"],
              "CAL": ["HCAL", "HCAL_ADT", "CALI", "CALIPER", "CAL", "CALL"],
              "DENS": ["HROM", "RHOM", "DNC", "RHOC", "RHOB", "DENS"]
          }
      },
      "Param_alias": {
          "TDD": ["TDD", "TDD1", "ADD", "DD", "DRIL"],
          "BHT": ["BHT", "BHT1", "MRT", "TMAX", "XTP", "BLT"],
          "CDL": ["CDL","CDL1","CSGL","CBL","CBL1","CSGL"]
      },
      "Units": {
          "DEPTH": "m",
          "CAL": "in",
          "DENS": "g/c3",
      },
      "Descriptions": {
          "DEPTH": "Depth",
          "CAL": "Caliper",
          "DENS": "Density",
      }
  }

.. tip::
   The list of aliases is ordered by SME preference. 

.. note::
  Skippy still requires an SME to determine which curve names are used in their LAS data, and which properties they need to be aliased to.
  A useful contribution would be a script that assists with this data exploration task.

**Special Curve Merging Logic** 
When multiple indexed curves exist for the same measurement type (e.g., GR, GR:1, GR:2):

1. **Priority Order**:
   - If canonical name exists (e.g., ``GR``), use it directly
   - If only indexed variants exist (e.g., ``GR:1``, ``GR:2``), merge them using the first as base
2. **Gap Filling**: Missing values (nulls) in the base curve are filled from subsequent indexed curves using pandas ``combine_first()``
3. **Result**: A single consolidated curve per alias with maximum data coverage

This merging approach prioritises data completeness over quality and internal consistency.

.. _config_db:

Database Configuration (Optional)
---------------------------------

Skippy can be powered-up with an external data source, such as a database connection. 
For Skippy inside GSWA, this is the WAPIMS database, which was also used to develop the Skippy tool.
Note that mnemonics in the provided SME config suit those found in the WAPIMS database extract, and may need adjusting for those used in your data.

Well metadata are queried using the ``database_well_metadata.json`` config, and used as a source of truth to add or replace values in the ~W and ~P sections.

Well survey data are queried using the ``database_survey_data.json`` config, and used for desurvey calculation in :ref:`desurvey`, an optional final step.

Database configs use the gswa_atratus database configuration, which uses SQLAlchemy.
Documentation for gswa-atratus are available at https://github.com/Geological-Survey-of-Western-Australia.
The actual SQL database connection is handled by SQLAlchemy, which requires a valid connection url.
The typical form is ``dialect+driver://username:password@host:port/database``
See https://docs.sqlalchemy.org/en/20/core/engines.html#database-urls for details.

**Option 1: Local Database**

Point the ``sqlalchemy.url`` in the database config files to a local SQL Server or SQLite instance.
Then, adjust the SQL query by following the `gswa-atratus documentation`_.

.. _gswa-atratus documentation: https://https://github.com/Geological-Survey-of-Western-Australia/gswa-atratus

**Option 2: Pre-loaded DataFrames**

Load your own pandas DataFrames with the required schema:

.. code-block:: python

   import pandas as pd

   # Load data from CSV, excel, or other sources
   params_df = pd.read_csv("local_params.csv")
   survey_df = pd.read_excel("local_survey.xlsx")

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

.. danger::
  Presently (prior release):

  - Step 1 (HarmoniseParams) requires ``database_df`` - passing ``None`` will fail.
  - Step 5 (DeSurvey) requires ``survey_df`` - without it, Step 6 will also fail.
  - We aim to resolve these before releasing v1.

.. _config-id-lookup:

Database ID Conversion
^^^^^^^^^^^^^^^^^^^^^^

Databases can use look-up tables for IDs.
The ``harmonise_params.id_lookup`` function converts database ID values to readable codes.
For example, in WAPIMS the stored value for DATUM is an integer, not a useful string.
The harmonise_params id_lookup populates values into the mnemonics.

.. note::
   The lookup table is currently hardcoded in ``harmonise_params.py``.
   Future versions may externalise this to the expert config.


Database integration is handled through the ``load_wapims_data()`` function in ``steps/common.py``.

The function uses ``gswa_atratus`` for database connection management:

- Connects to WAPIMS via SQLAlchemy (connection string in JSON config)
- Executes SQL queries defined in the configuration files
- Returns DataFrames with column names matching configured mnemonics
- Logs warning and returns ``(None, None)`` if connection fails

External users without WAPIMS access should provide alternative DataFrames or skip the database-dependent steps. See :doc:`configuration` for details.


Configuration Reference
-----------------------
Steps are controlled by the following configuration options.

+-------------------+------------------------------------------------------+----------------------------------------------------------------+
| Step              | Configuration                                        | Purpose of config                                              |
+===================+======================================================+================================================================+
| SafeReadLas       | Variable: ``__main__.py`` ``data_path``              | Define input folder containing LAS files                       |
+-------------------+------------------------------------------------------+----------------------------------------------------------------+
| HarmoniseParams   | | Config: Well parameter lookup ``params_cfg_path``  | | Define database connection for metadata                      |
|                   | | Config: SME Config                                 | | Define which metadata to include                             |
+-------------------+------------------------------------------------------+----------------------------------------------------------------+
| HarmoniseCurves   | Config: SME Config                                   | Configure Curve aliases, descriptions                          |
+-------------------+------------------------------------------------------+----------------------------------------------------------------+
| MergeCurves       | Config: SME Config                                   | Configure priority of Curves                                   |
+-------------------+------------------------------------------------------+----------------------------------------------------------------+
| ConvertUnits      | Config: SME Config ``metric_distance``               | Cleans and calculates coordinates, converts DEPTH if required  |
+-------------------+------------------------------------------------------+----------------------------------------------------------------+
| DeSurvey          | Config: Well survey ``database_survey_data.json``    | Define survey database connection                              |
+-------------------+------------------------------------------------------+----------------------------------------------------------------+
| WritetoDatabase   | Variable: ``__main__.py`` ``output_dir``             | | Define where output SQL database is saved                    |
|                   |                                                      | | Saved columns are hardcoded in the run step                  |
+-------------------+------------------------------------------------------+----------------------------------------------------------------+

Configuration System
^^^^^^^^^^^^^^^^^^^^

Skippy uses a hierarchical configuration with three layers:


2. **Database Connections** (``configs/database_*.json``)

   * ``database_well_metadata.json`` - Parameter harmonisation (Step 1)
   * ``database_survey_data.json`` - Deviation survey data (Step 5)

3. **Runtime Parameters** - Passed to ``Process`` initialization

   * ``database_df``, ``survey_df`` - Loaded database data
   * ``logger``, ``output_dir`` - Execution context



