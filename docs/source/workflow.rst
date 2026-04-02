Running Skippy
==============

Skippy processes LAS files in an input folder according an SME configuration file.
An optional database connection or table input can be used to populate missing metadata.
Each LAS file is Processed through a series of Steps, as detailed below.

.. code-block::

    ┌ Input (Original LAS File)
    │◄── Configuration Files (``configs/*.json``)
    │◄┈┈ Optional Input External Database Connection (Parameters & Survey Data)
    │
    │                 gswa-atratus.Process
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


The primary starting point for Skippy is the ``__main__.py`` script. It has one configurable option, defining the filepath to the full configuration file.

    - ``sme_config_path`` - Location of the SME configuration JSON file, defaulting to ``./configs/skippy_expert_config.json``. See :ref:`sme_config` for details on how to use this file.   

Other program settings exists within the sme_config, while database connections are defined within the :doc:`configuration` files.
Important program settings for the user to set in "program_settings" are:

    - ``data_path`` - Location of your extracted input LAS files.
    - ``output_dir`` - Where to save resulting harmonised LAS files and logs.
    - ``params_cfg_path`` `(optional)` - `gswa-atratus` style SQL query JSON for database used to populate metadata fields.
    - ``desurvey_cfg_path`` `(optional)` - `gswa-atratus` style SQL query JSON for database used for Desurvey calculation.

Configuration beyond these standard items is done within the Python code itself.
Changing these options requires cloning the Skippy codebase and modifying the Python code directly.

Once all options have been set, process LAS files through the steps by running the script.

   .. code-block:: bash

      python __main__.py

.. tip::
   The ``__main__.py`` script and ``configs/`` in https://github.com/Geological-Survey-of-Western-Australia/Skippy/tree/v0.4.0 reflect the configuration used for the first Skippy release.

.. _process:

**Process**

Skippy follows a modular pipeline built on the ``gswa_atratus.cygnet.Process`` framework, described in `the gswa-atratus documentation <https://gswa-atratus.readthedocs.io/en/latest/core_workflow/>`_ .
This design ensures maintainable, testable, and extendable code while providing standard :doc:`logging` and error handling.
All files being harmonised have a separate Process inside the main script. 

.. note::
    Each LAS file is independently processed. 
    This enables parallel processing, controlled through variables in the ``__main__.py`` script.
    The considerations for number of threads to use are (in order):

        1. Max simultaneous connections to query values from the SQL database.
        2. Available cpu cores.
        3. Disk write speed for output directory.
        4. Disk read speed for input directory.

.. tip:: The released version of Skippy supports parallel processing using Python concurrent futures, but does not include the small amount of wrapper code demonstrating its use. It has not been thoroughly tested, but significantly speeds up harmonising large datasets.

.. _steps:

**Steps**

Skippy harmonises LAS files using a Process consisting of a pipeline of sequential steps.
All steps implement the ``gswa_atratus.cygnet.Step`` interface.
Each Step in the Process performs one component of the harmonisation, and passes it to the next step.
If any step returns ``None``, the Process for that file stops and logs the failure.

See the :ref:`step_catalogue` for a guide to steps and their usage.

.. tip::
    Steps perform a series of checks prior to running, to validate if the configuration and input LAS file are valid for the Step.
    These are performed within the ``Step.canhandle()`` method.
    Data or configs that do not conform to the checks will cause that Step to fail, and the cause will be logged in the KnownException log, as described in :doc:`logging`.


The ``__main__.py`` Script
--------------------------

.. note::
    The example code presented here is a simplified guide to the ``__main__.py`` script available in the Skippy repository.
    It is not expected to run.

    The following example includes optional database access.
    Users without database access should modify their configuration accordingly, or disable them by setting the database cfg_paths to ``None``.

The breakdown of the main script starts with importing the required packages and reading program settings from the SME config.
``gswa_atratus`` is GSWA's companion package that provides generalised tools for geodata programs like Skippy.

.. code-block:: python
    :linenos:
    :lineno-start: 1
    
    import gswa_atratus as atratus  # Other packages are not shown
    import gswa_skippy as skippy

First, the SME config described in :ref:`sme_config` is loaded.

.. code-block:: python
    :linenos:
    :lineno-start: 3

    # Load main config
    sme_config = json.loads(sme_config_path.read_text(encoding="utf-8"))

    # Configure data paths specified in the program settings within the SME config
    program_settings = sme_config["program_settings"]
    
    data_path = program_settings["data_path"]
    output_dir = program_settings["output_dir"]
    params_cfg_path = program_settings["params_cfg_path"]  # For param harmonising
    desurvey_cfg_path = program_settings["desurvey_cfg_path"]  # For desurvey

    # And load the data
    las_files = list(data_path.rglob("*.las"))

.. _load_wapims_data:

Then, if configured, the external database is queried for metadata updates to apply to the LAS file. See :ref:`config_db`.

.. code-block:: python
    :linenos:
    :lineno-start: 16

    params_df = load_wapims_data(params_cfg_path)  # Example if metadata database is configured.
    desurvey_df = None  # Example if no well survey database connection is available.

.. _logging code:

Next, the workflow initiates the gswa-atratus logging system. See :doc:`logging` for details.

.. code-block:: python
    :linenos:
    :lineno-start: 18

    logger = atratus.use_gdt_logging(
        name="gswa_skippy",
        log_dir=output_dir,
        use_excepthook=True,
        gdtprocess_format="%(asctime)s: %(name)s:%(lineno)s | %(levelname)s | %(message)s",
    )

.. _workflow_code:  

Finally, iterating over each file in the input data folder, it creates a :ref:`Process <Process>` for each file ...

.. code-block:: python
    :linenos:
    :lineno-start: 24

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

adds the :ref:`steps <Steps>` ... 

.. code-block:: python
    :linenos:
    :lineno-start: 35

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

and runs the Process.

.. code-block:: python
    :linenos:
    :lineno-start: 47

            # Process file
            result = process.start()

Outputs
-------
Processing creates output files in the specified output directory:

* **Log Files**: ``gdt.log`` and ``KnownExceptions.log``. Review :doc:`logging` for details.
* **Intermediate Files**  ``(outputs/Step_*/)``: Resulting LAS files for Steps that have ``save=True``.
* **Final LAS Files**: Harmonised output after all steps are contained in the final step folder.
* **Database**: Optionally written SQLite database containing configured data.


.. _step_catalogue:

Step Catalogue
--------------
+-----+------------------+-----------------------------------------------------+
| No. | Step Name        | Description                                         |
+=====+==================+=====================================================+
| 0   | SafeReadLas      | Validates and reads LAS files with error handling.  |
+-----+------------------+-----------------------------------------------------+
| 1   | HarmoniseParams  | |Standardises ~Well and ~Param metadata, optionally |
|     |                  | populate missing values using external database     |
|     |                  | lookup.                                             |
|     |                  |                                                     |
|     |                  | |The value in ``DATUM`` is used to populate the     |
|     |                  | appropriate elevation reference mnemonic (EDF, EKB, |
|     |                  | or ERT) with the value of                           |
|     |                  | ``DepthReferenceAboveDatum``.                       |
+-----+------------------+-----------------------------------------------------+
| 2   | HarmoniseCurves  | Harmonises curve metadata and mnemonics.            |
+-----+------------------+-----------------------------------------------------+
| 3   | MergeCurves      | Populates configured curves based on SME config.    |
|     |                  |                                                     |
|     |                  |                                                     |
+-----+------------------+-----------------------------------------------------+
| 4   | ConvertUnits     | Adds UTM coordinates using LATI/LONG coordinates.   |
+-----+------------------+-----------------------------------------------------+
| 5   | DeSurvey         | Calculates cartesian wellpath using wellpathpy.     |
|     |                  |                                                     |
|     |                  |                                                     |
+-----+------------------+-----------------------------------------------------+
| 6   | WritetoDatabase  | Exports configured data to database.                |
+-----+------------------+-----------------------------------------------------+

.. _Extending:

Custom Steps
------------
Skippy is currently used to clean large volumes of LAS *metadata*, for integration of many wells in large scale studies.
No *data* validation steps are included, but these could be added to the pipeline.
For example, checking for anomalous values and missing values.
To do this, define a new ``Step`` subclass and include it at the end of the ``Process`` in ``__main__.py``.
The parent Step class is defined in GSWA's gswa-atratus package.
A custom Step can be created by subclassing this, defining its functions, and executing them in the run() method. 
An example is shown below.

.. code-block:: python

    from gswa_atratus import Step
    import lasio

    def substep_1(las):
        """Detail what this component of the Step does."""
        # Perform or prepare a transform
        return las
    
    def substep_2(las)
        """Detail the second component of the full Step."""
        # Finish the transform
        return las

    class MyCustomStep(Step):
    """Document the summary purpose of the Step here.."""

        def canhandle(self, input_: lasio.LASFile, global_cfg: dict[str, Any]) -> bool:
            """Specify conditions under which Step is expected to run - e.g. data or config prerequisites."""
            check = {"Data is LAS file": isinstance(input_, lasio.LASFile)}
            if all(check.values()):
                self.input_ = input_
                self.global_cfg = global_cfg
                return True
            else:
                self.logger.critical(
                    "%s did not pass input checks [%s] for file %s",
                    type(self).__name__,
                    check,
                    global_cfg["input_"].name,
                )
                return False

        def run(self) -> lasio.LASFile | None:
            """Runs the functions that comprise the Step."""
            try:
                las = substep_1(self.input_)
                las = substep_2(las)
                return las
            except Exception as exc:
                self.logger.warning(
                    "KnownException:",
                    exc_info=True,
                    extra={
                        "process_": "Skippy",
                        "step_": type(self).__name__,
                        "input_": self.global_cfg["input_"].name,
                    },
                )
                return None

.. _unitconversion:

**Unit Conversion**

One important aspect of standardising LAS file with Skippy is handling items with units that are not the same as the SME configured preferred unit.
Skippy will convert DEPTH index from feet to metres, and the associated interval START, STOP, and STEP items.
Beyond this, Skippy currently has minimal unit conversion in place.

Currently, it will attempt to standardise interchangeable units where possible (i.e. renaming physically interchangeable units to a common name, such as "ft" to "f", "PERC" to "%").
Skippy will detect and log when unit conversion is required, and has code in place ready to extend Skippy for each required unit conversion.

Please help by suggesting, or even adding new unit conversions (ideally using `pint. <https://pint.readthedocs.io/en/stable/>`_), see :doc:`contributing`.
