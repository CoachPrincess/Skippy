Skippy and you
==============

General workflow
----------------

Skippy follows a modular pipeline built on the ``geo_digital_tools.cygnet.Process`` framework.
This design ensures maintainable, testable, and extendable code while providing standard logging and error handling.
Each step performs one component of the harmonisation, and passes it to the next step.
If any step returns ``None``, the pipeline stops and logs the failure.

.. code-block::

    ┌ Input (Original LAS File)
    │◄── Configuration Files (``configs/*.json``)
    │◄┈┈ Optional Input External Database Connection (Parameters & Survey Data)
    │
    │                 geo-digital-tools.Process
    └─────► Step 0: SafeReadLas
            └─► Step 1: HarmoniseParams
                └─► Step 2: HarmoniseCurves
                    └─► Step 3: MergeCurves
                        └─► Step 4: ConvertUnits
                            ├─► Step 5: DeSurvey
                            │   └─► Step 6: WritetoDatabase
     ┌──────────────────────┘       └─────────────┐
     ▼                                            ▼
   Output (Harmonised LAS file)                 Output (Harmonised Database)


Process
^^^^^^^

.. code-block:: python

   skippy_process = cygnet.Process(
       "Skippy",
       input_=input_file,
       expert_config=sme_config,       # Expert knowledge rules
       output_dir=output_dir,
       database_df=params_df,          # WAPIMS parameter data
       survey_df=desurvey_df,          # WAPIMS survey data
       logger=logger,
   )


Steps
^^^^^

All steps implement the ``geo_digital_tools.cygnet.Step`` interface:

.. code-block:: python

   def canhandle(self, input_: lasio.LASFile, global_cfg: dict[str, Any]) -> bool:
       """Validate input and configuration before processing."""
       # checks conditions will allow Step to run

   def run(self) -> lasio.LASFile | None:
       """Execute processing and return transformed LAS file."""
        # Run functions that harmonise the LAS file part for this Step

The pipeline executes steps sequentially, with each step receiving the output LAS file from the previous step.

0. **SafeReadLas** - Validates and reads LAS files with error handling
1. **HarmoniseParams** - Standardises ~Well and ~Param metadata, optionally populate missing values using external database lookup
2. **HarmoniseCurves** - Harmonises curve metadata and mnemonics
3. **MergeCurves** - Populates configured curves based on SME config
4. **ConvertUnits** - Adds UTM coordinates using LATI/LONG coordinates
5. **DeSurvey** - Calculates cartesian wellpath using wellpathpy
6. **WritetoDatabase** - Exports configured data to database

The following documentation aims to explain each Step and its configuration in detail.
For overall application usage examples and configuration, see :doc:`basic_usage`.

.. note::
   Use ``save=True`` in step initialisation to write intermediate LAS files for debugging.

Error Handling
^^^^^^^^^^^^^^

Steps use try-except blocks to catch and log exceptions:

.. code-block:: python

   try:
       las = process_data(self.input_)
       return las
   except Exception as exc:
       self.logger.info("KnownException:", exc_info=True, extra={
           "process_": "Skippy",
           "step_": type(self).__name__,
           "input_": self.global_cfg["input_"].name,
       })
       return None

Exceptions are split into those relevant to the SME, and those addressable by the developer/maintainers.
Review :ref:`logging`: for details.

Configuration System
^^^^^^^^^^^^^^^^^^^^

Skippy uses a hierarchical configuration with three layers:

1. **Expert Knowledge** (``skippy_expert_config.json``)

   * Curve and parameter name mappings (``Param_alias``, ``Sections.Curve_alias``)
   * Standard units and descriptions (``Units``, ``Descriptions``)
   * Section field ordering (``Sections.Version``, ``Sections.Well``, ``Sections.Parameter``)
   * Processing preferences (``metric_distance``)

2. **Database Connections** (``configs/gdt_wapims_*.json``)

   * ``gdt_wapims_view_wells.json`` - Parameter harmonisation (Step 1)
   * ``gdt_wapims_survey.json`` - Deviation survey data (Step 5)

3. **Runtime Parameters** - Passed to ``Process`` initialization

   * ``database_df``, ``survey_df`` - Loaded database data
   * ``logger``, ``output_dir`` - Execution context

See :doc:`expert_config_reference` and :doc:`configuration` for detailed structure.



Skippy for the Developer
------------------------

WAPIMS Data Loading
^^^^^^^^^^^^^^^^^^^

Database integration is handled through the ``load_wapims_data()`` function in ``steps/common.py``:

.. code-block:: python

   from cygnet_skippy.steps.common import load_wapims_data
   from pathlib import Path

   # Load parameter and survey data from WAPIMS
   params_df, survey_df = load_wapims_data(
       Path("configs/gdt_wapims_view_wells.json"),
       Path("configs/gdt_wapims_survey.json")
   )

   # Returns (DataFrame, DataFrame) on success, (None, None) on connection failure
   # Step 1 (HarmoniseParams) and Step 5 (DeSurvey) will skip if DataFrames are None

   # Pass to Process initialization
   skippy_process = cygnet.Process(
       "Skippy",
       database_df=params_df,    # Used by Step 1: HarmoniseParams
       survey_df=survey_df,      # Used by Step 5: DeSurvey
       ...
   )

The function uses ``geo_digital_tools`` for database connection management:

- Connects to WAPIMS via SQLAlchemy (connection string in JSON config)
- Executes SQL queries defined in the configuration files
- Returns DataFrames with column names matching configured mnemonics
- Logs warning and returns ``(None, None)`` if connection fails

External users without WAPIMS access should provide alternative DataFrames or skip the database-dependent steps. See :doc:`configuration` for details.

Logging Architecture
--------------------

Structured Logging
^^^^^^^^^^^^^^^^^^

Skippy uses structured logging with consistent field names across all steps:

.. code-block:: python

   # Standard pattern used in all steps
   self.logger.info(
       "KnownException:",
       exc_info=True,
       extra={
           "process_": "Skippy",
           "step_": type(self).__name__,
           "input_": self.global_cfg["input_"].name,
       }
   )

The ``extra`` dictionary provides structured context that can be filtered and analyzed:

- ``process_``: Always "Skippy" (identifies the application)
- ``step_``: Step class name (e.g., "HarmoniseParams", "DeSurvey")
- ``input_``: Original LAS filename being processed

Note the trailing underscores (``process_``, ``step_``, ``input_``) - these distinguish Skippy's custom fields from Python's built-in logging attributes.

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