Architecture
============

Overview
--------

Skippy follows a modular, pipeline-based architecture built on the ``geo_digital_tools.cygnet.Process`` framework. This design ensures maintainable, testable, and extensible code while providing comprehensive logging and error handling.

System Architecture
-------------------

High-Level Design
^^^^^^^^^^^^^^^^^

.. code-block::

   Input LAS Files
        │
        ├──► WAPIMS Database (Parameters & Survey Data)
        ├──► Configuration Files (configs/*.json)
        │
        ▼
   Processing Pipeline (7 Steps)
        │
        ├─► Step 0: SafeReadLas
        ├─► Step 1: HarmoniseParams
        ├─► Step 2: HarmoniseCurves
        ├─► Step 3: MergeCurves
        ├─► Step 4: ConvertUnits
        ├─► Step 5: DeSurvey
        └─► Step 6: WritetoDatabase
        │
        ▼
   Output (Harmonised LAS + Database)

Core Components
---------------

Process Framework
^^^^^^^^^^^^^^^^^

Skippy uses ``geo_digital_tools.cygnet.Process`` to manage the 7-step pipeline with:

* Sequential step execution with dependency tracking
* Comprehensive error handling and logging
* Process state and history management

Initialization requires configuration files and database connections:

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

Processing Pipeline
-------------------

Step Interface
^^^^^^^^^^^^^^

All steps implement the ``geo_digital_tools.cygnet.Step`` interface:

.. code-block:: python

   def canhandle(self, input_: lasio.LASFile, global_cfg: dict[str, Any]) -> bool:
       """Validate input and configuration before processing."""

   def run(self) -> lasio.LASFile | None:
       """Execute processing and return transformed LAS file."""

Step 0 accepts ``Path`` as input; all others accept ``lasio.LASFile``. Step 6 returns ``bool`` instead of ``LASFile``.

Pipeline Steps
^^^^^^^^^^^^^^

The pipeline executes seven sequential steps. Each step receives the output from the previous step and passes its result to the next.

0. **SafeReadLas** - Validates and reads LAS files with error handling
1. **HarmoniseParams** - Standardises well parameters using WAPIMS lookup
2. **HarmoniseCurves** - Harmonises curve metadata and mnemonics
3. **MergeCurves** - Consolidates duplicate curves based on quality metrics
4. **ConvertUnits** - Converts lat/lon to UTM coordinates
5. **DeSurvey** - Calculates 3D wellpath using wellpathpy
6. **WritetoDatabase** - Exports GR and location data to SQLite

For detailed usage examples and configuration, see :doc:`basic_usage`.

.. note::
   Use ``save=True`` in step initialization to write intermediate LAS files for debugging.

Data Flow Architecture
----------------------

Pipeline Execution
^^^^^^^^^^^^^^^^^^

The ``Process`` framework automatically manages data flow between steps. Users only need to Initialise and start the process:

.. code-block:: python

   # Initialise process with input file
   process = cygnet.Process("Skippy", input_=Path("data/well.las"), ...)

   # Add all steps
   process.addstep(step_0)  # SafeReadLas
   process.addstep(step_1)  # HarmoniseParams
   # ... add remaining steps

   # Execute pipeline
   result = process.start()

   # Check completion status
   if "end" in process.step_history:
       print("Pipeline completed successfully")
   else:
       failed_step = list(process.step_history)[-1]
       print(f"Pipeline failed at: {failed_step}")

Each step receives a ``lasio.LASFile`` object (or ``Path`` for Step 0), processes it, and returns the transformed object for the next step. If any step returns ``None``, the pipeline stops and logs the failure.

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

All exceptions are logged to ``KnownExceptions.log`` for review. See :doc:`troubleshooting` for details.

Configuration Architecture
--------------------------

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

Database Integration
--------------------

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

Log Levels
^^^^^^^^^^

Skippy's logging strategy prioritizes operational clarity:

* **INFO**: KnownExceptions and processing flow (most common - see :doc:`troubleshooting`)
* **DEBUG**: Detailed information (file saves, intermediate results)
* **WARNING**: Database connection failures, file write failures
* **ERROR**: Rarely used (most errors are logged as INFO-level KnownExceptions)
* **CRITICAL**: Not used in current implementation

Log Files
^^^^^^^^^

Logs are written to the ``log_dir`` specified in ``gdt.use_gdt_logging()``:

.. code-block:: python

   logger = gdt.use_gdt_logging(
       name="cygnet_skippy",
       log_dir="outputs/",  # Log file location
       use_excepthook=True,
   )

Typical log files include:

- ``gdt.log`` - Main processing log (all steps)
- ``KnownExceptions.log`` - Captured exceptions requiring manual review

For troubleshooting guidance, see :doc:`troubleshooting`.

Testing Architecture
--------------------

Test Organization
^^^^^^^^^^^^^^^^^

Unit tests reside in ``tests/unit/`` and cover individual processing steps (SafeReadLas, HarmoniseParams, MergeCurves) and utility functions. Tests use pytest fixtures for LAS file objects and configuration data.

Run tests with ``pytest`` after installing dev dependencies (see :doc:`installation`).
