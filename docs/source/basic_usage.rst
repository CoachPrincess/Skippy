Basic Usage
===========

This guide covers the fundamental usage patterns for Skippy's petrophysical data harmonisation.

Quick Start
-----------

The primary starting point for Skippy is the ``__main__.py`` script.
Several main user options exist:

    - ``data_path`` - Location of your extracted input LAS files.
    - ``output_dir`` - Where to save resulting harmonised LAS files and logs.
    - ``sme_config_path`` **(important!)** - Location of the SME configuration JSON file. See :ref:`sme_config` for details.   
    - ``params_cfg_path`` `(optional)` - `geo-digital-tools` style SQL query JSON for database used to populate metadata fields.
    - ``desurvey_cfg_path`` `(optional)` - `geo-digital-tools` style SQL query JSON for database used for Desurvey calculation.

Once these options have been set, process LAS files through the steps by running the script.

   .. code-block:: bash

      python __main__.py

.. tip::
   The ``__main__.py`` script and ``configs/`` in https://github.com/Geological-Survey-of-Western-Australia/Skippy/tree/v1.0.0 reflect the configuration used for the Skippy data release.

The ``__main__.py`` Script
--------------------------

.. note::
    This is a generalised summary of the ``__main__.py`` script available in the Skippy repository.
    It is not expected to run.

User configuration
^^^^^^^^^^^^^^^^^^

.. code-block:: python
    :linenos:
    :lineno-start: 1

    from pathlib import Path
    from tqdm import tqdm

    # User input variables
    data_path=Path("./inputs")
    output_dir=Path("./outputs")
    sme_config_path = Path("configs/skippy_expert_config.json")
    params_cfg_path = Path("configs/gdt_wapims_view_wells.json")  # Optional: For param harmonsing
    desurvey_cfg_path = Path("configs/gdt_wapims_survey.json")  # Optional: For desurvey

    # Load configs provided above
    las_files = list(data_path.rglob("*.las"))
    sme_config = json.loads(sme_config_path.read_text(encoding="utf-8"))
    params_df = load_wapims_data(params_cfg_path)  # Example if metadata database is configured.
    desurvey_df = None  # Example if no well survey database connection is available.
    

Logging
^^^^^^^

The logging system is intended to generate reports that help prioritise code and data issues.
For example, if files are failing due to an unknown mnemonic, the SME can focus on defining it within the SME config.
To initialise the recommended logging system, call ``gdt.use_gdt_logging()`` near the top of the script. 
Skippy also includes a custom exception hook which will log errors that cause the code to quit unexpectedly.

.. code-block:: python
    :linenos:
    :lineno-start: 16

    logger = gdt.use_gdt_logging(
        name="cygnet_skippy",
        log_dir=output_dir,
        use_excepthook=True,
        gdtprocess_format="%(asctime)s: %(name)s:%(lineno)s | %(levelname)s | %(message)s",
    )

When processing fails, consult the logs in the output_dir:

1. Check ``gdt.log`` for program errors, and indication that issues are present in the KnownException log.
   
    e.g. ``2025-01-01 12:00:00,000: cygnet_skippy:84 | INFO | "Empress 1 & 1A.las" failed during: Step_1_HarmoniseParams. Check Known Exceptions log file.``

2. Check ``KnownExceptions.log`` for detailed error information addressable by the SME.
   
    e.g. ``2025-01-01 12:00:00,000: cygnet_skippy."Empress 1 & 1A".Process.HarmoniseParams:463 | INFO | KnownException: -> ValueError("could not convert string to float: '1a'")``

3. Examine intermediate outputs if ``save=True`` was used for that Step.

Process and Steps
^^^^^^^^^^^^^^^^^

Skippy harmonises LAS files using a Process consisting of a pipeline of sequential steps.
The steps are described in greater details in :doc:`api/cygnet_skippy.steps`.

1. **SafeReadLas** - Validates and reads LAS files
2. **HarmoniseParams** - Standardises parameters using WAPIMS
3. **HarmoniseCurves** - Harmonises curve metadata and mnemonics
4. **MergeCurves** - Consolidates duplicate curves
5. **ConvertUnits** - Converts coordinates (LATI/LONG → XCOORD/YCOORD)
6. **DeSurvey** - Calculates 3D wellpath using wellpathpy
7. **WritetoDatabase** - Exports selected data to configured database

.. note::

    The example illustrates database access.
    Users without database access should modify their configuration accordingly, by setting the database cfg_paths to ``None``.
    In this example, the DeSurvey step would fail, unless the input LAS file already contains the appropriate survey data.

.. code-block:: python
    :linenos:
    :lineno-start: 22

    successful = 0
    failed = 0

    for las_file in tqdm(las_files, desc="Processing"):
        try:
            process = cygnet.Process(
                "Skippy",
                input_=las_file,
                expert_config=sme_config,
                output_dir=output_dir,
                database_df=params_df,
                survey_df=desurvey_df,
                logger=logger,
            )

            # Add steps
            for step in [
                skippy.SafeReadLas("Step_0_File_Validation", save=True),
                skippy.HarmoniseParams("Step_1_HarmoniseParams", save=True),
                skippy.HarmoniseCurves("Step_2_MetaDataValidation", save=True),
                skippy.MergeCurves("Step_3_CurveMerging", save=True),
                skippy.ConvertUnits("Step_4_CalculateUnits", save=False),
                skippy.DeSurvey("Step_5_Desurvey", save=True),
                skippy.WritetoDatabase("Step_6_DB_Load")
                # You can extend Skippy by adding new steps here.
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

    print(f"Complete: {successful} successful, {failed} failed. See logs for details.")

.. tip::
    Skippy will process all LAS files in the folder, one after the other.
    To process more files at the same time, see :ref:`parallel`.

Output Files
^^^^^^^^^^^^

Processing creates output files in the specified output directory:

* **Log Files**: ``gdt.log`` and ``KnownExceptions.log``
* **Intermediate Files**  ``(outputs/Step_*/)``: Resulting LAS files for Steps that have ``save=True``.
* **Final LAS Files**: Harmonised output after all steps are contained in the final step folder.
* **Database**: Optionally written SQLite database containing configured data.

Next Steps
----------

* :doc:`configuration` - Configure expert rules and database connections

..
    * :doc:`troubleshooting` - Diagnose and fix common issues
    * :doc:`architecture` - Understand the system architecture
