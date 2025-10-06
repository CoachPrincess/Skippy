Basic Usage
===========

This guide covers the fundamental usage patterns for Skippy's petrophysical data harmonisation.

Quick Start
-----------

The fastest way to try Skippy is using the provided ``__main__.py``:

1. Update paths in ``__main__.py``:

   - ``output_dir`` - Where to save results
   - ``data_path`` - Location of your LAS files

2. Run the pipeline:

   .. code-block:: bash

      python __main__.py

.. tip::
   For a complete, production-ready implementation, see ``__main__.py`` in the project root.

Processing Pipeline
-------------------

Skippy processes LAS files through a 7-step sequential pipeline:

0. **SafeReadLas** - Validates and reads LAS files
1. **HarmoniseParams** - Standardizes parameters using WAPIMS
2. **HarmoniseCurves** - Harmonizes curve metadata and mnemonics
3. **MergeCurves** - Consolidates duplicate curves
4. **ConvertUnits** - Converts coordinates (lat/lon → UTM)
5. **DeSurvey** - Calculates 3D wellpath using wellpathpy
6. **WritetoDatabase** - Exports GR and location data to SQLite

Data flow: **Input LAS files → Database lookup (WAPIMS) → Sequential processing steps → Harmonised output**

Processing Single Files
------------------------

.. code-block:: python

   import json
   from pathlib import Path
   from geo_digital_tools import cygnet
   import geo_digital_tools as gdt
   import cygnet_skippy as skippy
   from cygnet_skippy.steps.common import load_wapims_data

   # Load WAPIMS database connections
   params_df, desurvey_df = load_wapims_data(
       Path("configs/gdt_wapims_view_wells.json"),
       Path("configs/gdt_wapims_survey.json")
   )

   # Setup logging
   logger = gdt.use_gdt_logging(
       name="cygnet_skippy",
       log_dir="outputs",
       use_excepthook=True
   )

   # Load expert configuration
   with open("configs/skippy_expert_config.json") as f:
       config = json.load(f)

   # Initialize process
   input_file = Path("data/example.las")
   output_dir = Path("outputs")
   output_dir.mkdir(exist_ok=True, parents=True)

   process = cygnet.Process(
       "Skippy",
       input_=input_file,
       expert_config=config,
       output_dir=output_dir,
       database_df=params_df,
       survey_df=desurvey_df,
       logger=logger
   )

   # Add processing steps
   steps = [
       skippy.SafeReadLas("Step_0_File_Validation", save=True),
       skippy.HarmoniseParams("Step_1_HarmoniseParams", save=True),
       skippy.HarmoniseCurves("Step_2_MetaDataValidation", save=True),
       skippy.MergeCurves("Step_3_CurveMerging", save=True),
       skippy.ConvertUnits("Step_4_CalculateUnits", save=False),
       skippy.DeSurvey("Step_5_Desurvey", save=True),
       skippy.WritetoDatabase("Step_6_DB_Load")
   ]

   for step in steps:
       process.addstep(step)

   # Execute processing
   result = process.start()

   # Check results
   if "end" in process.step_history:
       print(f"✓ Successfully processed {input_file.name}")
   else:
       print(f"✗ Failed at: {list(process.step_history)[-1]}")

.. note::
   **Database Requirements**: This example requires WAPIMS database access. External users without database access should modify the configuration accordingly.

Batch Processing
----------------

.. code-block:: python

   from pathlib import Path
   from tqdm import tqdm

   def process_batch(input_dir: Path, output_dir: Path,
                     config: dict, params_df, desurvey_df, logger):
       """Process all LAS files in a directory."""
       las_files = list(input_dir.rglob("*.las"))
       successful = 0
       failed = 0

       for las_file in tqdm(las_files, desc="Processing"):
           try:
               # Create fresh process for each file
               process = cygnet.Process(
                   "Skippy",
                   input_=las_file,
                   expert_config=config,
                   output_dir=output_dir,
                   database_df=params_df,
                   survey_df=desurvey_df,
                   logger=logger
               )

               # Add steps (create fresh instances)
               for step in [
                   skippy.SafeReadLas("Step_0_File_Validation", save=True),
                   skippy.HarmoniseParams("Step_1_HarmoniseParams", save=True),
                   skippy.HarmoniseCurves("Step_2_MetaDataValidation", save=True),
                   skippy.MergeCurves("Step_3_CurveMerging", save=True),
                   skippy.ConvertUnits("Step_4_CalculateUnits", save=False),
                   skippy.DeSurvey("Step_5_Desurvey", save=True),
                   skippy.WritetoDatabase("Step_6_DB_Load")
               ]:
                   process.addstep(step)

               # Process file
               result = process.start()

               if "end" in process.step_history:
                   successful += 1
               else:
                   failed += 1
                   logger.error(f"Failed at: {list(process.step_history)[-1]}")

           except Exception as e:
               failed += 1
               logger.error(f"Exception: {str(e)}")

       print(f"Complete: {successful} successful, {failed} failed")
       return successful, failed

   # Example usage
   # successful, failed = process_batch(
   #     input_dir=Path("data/las_files"),
   #     output_dir=Path("outputs"),
   #     config=config,
   #     params_df=params_df,
   #     desurvey_df=desurvey_df,
   #     logger=logger
   # )

Output Files
------------

Processing creates output files in the specified output directory:

* **Intermediate Files**: Saved at each step when ``save=True``
* **Final LAS File**: Harmonised output after all steps
* **Database**: SQLite database with GR and location data
* **Log Files**: ``gdt.log`` and ``KnownExceptions.log``

Logging
-------

Logs are written to the output directory:

- ``KnownExceptions.log`` - Processing errors with full context
- ``gdt.log`` - General processing log

Configure logging:

.. code-block:: python

   logger = gdt.use_gdt_logging(
       name="cygnet_skippy",
       log_dir="outputs/",
       use_excepthook=True,
       gdtprocess_format="%(asctime)s: %(name)s:%(lineno)s | %(levelname)s | %(message)s"
   )

When processing fails:

1. Check ``gdt.log`` for which file failed and at which step
2. Check ``KnownExceptions.log`` for detailed error information
3. Examine intermediate outputs if ``save=True`` was used

Next Steps
----------

* :doc:`configuration` - Configure expert rules and database connections
* :doc:`troubleshooting` - Diagnose and fix common issues
* :doc:`architecture` - Understand the system architecture
