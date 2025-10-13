Configuration
=============

Overview
--------

Skippy uses a configuration-driven approach where subject matter expert rules are captured in JSON configuration files.
This design allows for easy customisation of the harmonisation approach, without changing the code.

.. warning:: 
  Throughout this project, an *alias* refers to another measure of the same petrophysical property, determined by the SME's requirements.
  Exactness is not guaranteed.

Skippy uses two types of configuration files:

**Expert Domain Configuration (Provided):**

- ``configs/skippy_expert_config.json`` - Core harmonisation rules (curve aliases, parameter aliases, units, descriptions). 

.. tip::
  The file provided at https://github.com/Geological-Survey-of-Western-Australia/Skippy/tree/v1.0.0/configs/sme_config.json can be adjusted to suit other data harmonisation needs.

**Database Configurations (Optional):**

- ``configs/gdt_wapims_view_wells.json`` - Well parameter lookup (Step 1). These need to be designed to suit other databases if used.
- ``configs/gdt_wapims_survey.json`` - Deviation survey data (Step 5). These need to be designed to suit other databases if used.

.. note::
   For users with petrophysical database access in addition to their LAS files, see :ref:`config-db` for alternative data sources.

.. _sme_config:

SME Configuration
-----------------

``configs/skippy_expert_config.json`` contains the domain-specific rules to apply to each LAS file.
Because it is a JSON document, it is important to ensure valid syntax when editing the file - Using an IDE such as VS Code can help here.

**Config keys:**

- **Sections**: Define the mnemonics used and their order for each section.

  - **Version**: Define which mnemonics to include in ~Version.
  - **Well**: Define which mnemonics to include in ~Well.
  - **Parameter**: Define which mnemonics to include in ~Parameter.
  - **Curve_alias**: Define which mnemonics to include in ~Curves, AND the "aliased" mnemonics that can be used to populate the them.

- **Param_alias**: Define which "aliased" mnemonics can be used to populate the canonical mnemonics specified in Sections["Parameter"].
- **Units**: Define the preferred units for each configured mnemonic.
- **Descriptions**:  Define the preferred descrition for each configured mnemonic. Note the original mnemonic, unit and description will be stored in the final output description.

.. note:: 
  - In the ~V, ~W, ~P sections, the config specifies the standard set of mnemonics, those that cannot be populated are dropped.

  - In the ~C section, the data are more variable. Curves that directly match the top level curve or are an alias (e.g. `EHGR` and `BGCGHC` are both an alias of `GR`), will be included in the output as `GR`.

.. warning:: 
  Curves with mnemonics that are not present in the SME configuration will be removed from the harmonised LAS file.

.. See :doc:`expert_config_reference` for complete mnemonic lists.

An example SME config is as follows. Top level *Curve_alias* and *Param_alias* keys are the SME configured mnemonic, which will be used in output LAS files.
List items for each *_alias* are the configured *aliases* and will be renamed accordingly.
For example, ``GR`` has the aliases ``[EHGR, EHGR_STGC, ... GR]``.
Including itself as a mnemonic ensures correct behaviour -- ideally, the list of aliases is ordered by SME preference. 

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

.. note::
  Skippy still requires an SME to determine which curve names are used in their LAS data, and which properties they need to be aliased to.
  A useful contribution would be a script that assists with this data exploration task.

Database Configuration
----------------------

Database configs use the geo_digital_tools framework with SQLAlchemy.
Documentation for geo-digital-tools are available at https://github.com/Geological-Survey-of-Western-Australia.

Well metadata are queried using the ``gdt_wapims_view_wells.json`` config, and used as a source of truth to add or replace values in the ~W and ~P sections.

Well survey data are queried using the ``gdt_wapims_survey.json`` config, and used for desurvey calculation, an optional final step.

The SQL database connection is handled by SQLAlchemy, which requires a valid connection url.
The typical form is ``dialect+driver://username:password@host:port/database``
See https://docs.sqlalchemy.org/en/20/core/engines.html#database-urls for details.

.. tip::
   Test your database connection with ``cygnet_skippy.steps.common.load_wapims_data()`` to verify SQLAlchemy settings.

.. _config-db:

External Database Connections
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Skippy can be powered-up with an external data source, such as a database connection. 
For Skippy inside GSWA, this is the WAPIMS database, which was also used to develop the Skippy tool.
Note that mnemonics in the provided SME config suit those found in the WAPIMS database extract, and may need adjusting for those used in your data.

**Option 1: Local Database**

Point the ``sqlalchemy.url`` in the database config files to a local SQL Server or SQLite instance.
Then, adjust the SQL query by following the `geo-digital-tools documentation`_.

.. _geo-digital-tools documentation: https://https://github.com/Geological-Survey-of-Western-Australia/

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
In the case of WAPIMS, the stored value for DATUM is an integer, not a useful string.
The ``harmonise_params.id_lookup`` function converts database ID values to readable codes.

.. note::
   The lookup table is currently hardcoded in ``harmonise_params.py``.
   Future versions may externalise this to the expert config.

The harmonise_params Step populates values into the mnemonics, then uses the ``DATUM`` value to populate the appropriate elevation reference (EDF, EKB, or ERT) with the value of ``DepthReferenceAboveDatum``.


Configuration Reference
-----------------------

+-------------------+------------------------------------------------------+-----------------------------------------------+
| Step              | Configuration                                        | Purpose of config                             |
+===================+======================================================+===============================================+
| SafeReadLas       | Variable: ``__main__.py`` ``data_path``              | Define input folder containing LAS files      |
+-------------------+------------------------------------------------------+-----------------------------------------------+
| HarmoniseParams   | | Config: Well parameter lookup ``params_cfg_path``  | | Define database connection for metadata     |
|                   | | Config: SME Config                                 | | Define which metadata to include            |
+-------------------+------------------------------------------------------+-----------------------------------------------+
| HarmoniseCurves   | Config: SME Config                                   | Configure Curve aliases, descriptions         |
+-------------------+------------------------------------------------------+-----------------------------------------------+
| MergeCurves       | Config: SME Config                                   | Configure priority of Curves                  |
+-------------------+------------------------------------------------------+-----------------------------------------------+
| ConvertUnits      | Config: SME Config ``metric_distance``               | (Future use for depth unit harmonisation)     |
+-------------------+------------------------------------------------------+-----------------------------------------------+
| DeSurvey          | Config: Well survey lookup ``gdt_wapims_survey.json``| Define survey database connection             |
+-------------------+------------------------------------------------------+-----------------------------------------------+
| WritetoDatabase   | Variable: ``__main__.py`` ``output_dir``             | | Define where output SQL database is saved   |
|                   |                                                      | | Saved columns are hardcoded in the run step |
+-------------------+------------------------------------------------------+-----------------------------------------------+
