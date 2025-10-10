Basic Usage
===========

This guide covers the fundamental usage patterns for Skippy's petrophysical data harmonisation.

Quick Start
-----------

The primary starting point for Skippy is the ``__main__.py`` script.
Several main user options exist:

    - ``data_path`` - Location of your input LAS files.
    - ``output_dir`` - Where to save resulting harmonised LAS files and logs.
    - ``sme_config_path`` **(important!)** - Location of the SME configuration JSON file.
    - ``params_cfg_path`` `(optional)` - `geo-digital-tools` style SQL query JSON for database used to populate metadata fields.
    - ``desurvey_cfg_path`` `(optional)` - `geo-digital-tools` style SQL query JSON for database used for Desurvey calculation.

Once these options have been set, process LAS files through the steps by running the script.

   .. code-block:: bash

      python __main__.py

.. tip::
   The ``__main__.py`` script and ``configs/`` in https://github.com/Geological-Survey-of-Western-Australia/Skippy/tree/v1.0.0 reflect the configuration used for the Skippy data release.

Processing Pipeline
-------------------

Skippy processes LAS files through a pipeline of sequential steps.
The steps are described in greater details in :doc:`api/cygnet_skippy.steps`.

0. **SafeReadLas** - Validates and reads LAS files
1. **HarmoniseParams** - Standardises parameters using WAPIMS
2. **HarmoniseCurves** - Harmonises curve metadata and mnemonics
3. **MergeCurves** - Consolidates duplicate curves
4. **ConvertUnits** - Converts coordinates (LATI/LONG → XCOORD/YCOORD)
5. **DeSurvey** - Calculates 3D wellpath using wellpathpy
6. **WritetoDatabase** - Exports selected data to configured database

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

* **Intermediate Files**  *(outputs/Step_\*/)*: Resulting LAS files for Steps that have ``save=True``.
* **Final LAS Files**: Harmonised output after all steps will be in the final step folder.
* **Database**: Optionally written SQLite database containing configured data.
* **Log Files**: ``gdt.log`` and ``KnownExceptions.log``

Logging
-------

Logs are written to the output directory:

- ``gdt.log`` - Tracks issues with codebase, to be handled by a Developer.
    
    e.g. ``2025-01-01 12:00:00,000: cygnet_skippy:84 | INFO | "Empress 1 & 1A.las" failed during: Step_1_HarmoniseParams. Check Known Exceptions log file.``
- ``KnownExceptions.log`` - Tracks issues with data, to be handled by an SME.
    
    e.g. ``2025-01-01 12:00:00,000: cygnet_skippy."Empress 1 & 1A".Process.HarmoniseParams:463 | INFO | KnownException: -> ValueError("could not convert string to float: '1a'")``

To initialise this logging system, call use_gdt_logging() at the top of the script. 
The custom exception hook will log errors that cause the code to quit unexpectedly.

.. note:: The logging system is intended to be used to generate reports to help prioritise code and data issues resolution. For example, if 100 files fail step 1 due to an unknown mnemonic, the SME can focus on defining it.

.. code-block:: python

   logger = gdt.use_gdt_logging(
       name="cygnet_skippy",
       log_dir=output_dir,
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

..
    * :doc:`troubleshooting` - Diagnose and fix common issues
    * :doc:`architecture` - Understand the system architecture
