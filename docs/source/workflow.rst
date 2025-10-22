Workflow
========
Skippy processes LAS files in an input folder according an SME configuration file.
An optional database connection or table input can be used to populate missing metadata.
Each LAS file is Processed through a series of Steps, as detailed below.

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

.. _process:

Process
-------
Skippy follows a modular pipeline built on the ``geo_digital_tools.cygnet.Process`` framework.
This design ensures maintainable, testable, and extendable code while providing standard :ref:`logging` and error handling.
All files being harmonised have a separate Process inside the main script. 

.. note::
    Each LAS file is independently processed. 
    This enables parallel processing, controlled through variables in the ``__main__.py`` script.
    The considerations for number of threads to use are (in order):

        1. Max simultaneous connections to query values from the SQL database.
        2. Available cpu cores.
        3. Disk write speed for output directory.
        4. Disk read speed for input directory.

.. warning:: Parallel processing is in an experimental state. It has not been thoroughly tested.

.. _steps:

Steps
-----
Skippy harmonises LAS files using a Process consisting of a pipeline of sequential steps.
All steps implement the ``geo_digital_tools.cygnet.Step`` interface.
Each Step in the Process performs one component of the harmonisation, and passes it to the next step.
If any step returns ``None``, the Process for that file stops and logs the failure.

See the :ref:`step_catalogue` for a guide to steps and their usage.

.. tip::
    Steps perform a series of checks prior to running, to validate if the configuration and input LAS file are valid for the Step.
    These are performed within the ``Step.canhandle()`` method.
    Data or configs that do not conform to the checks will cause that Step to fail, and the cause will be logged in the KnownException log, as described in :ref:`logging`.


The ``__main__.py`` Script
--------------------------

.. note::
    The example code presented here is a simplified guide to the ``__main__.py`` script available in the Skippy repository.
    It is not expected to run.

    The following example includes optional database access.
    Users without database access should modify their configuration accordingly, or disable them by setting the database cfg_paths to ``None``.

The main script starts with importing the required packages and any remaining user configuration options.
``geo_digital_tools`` is GSWA's companion package that provides generalised tools for geodata programs like Skippy.

.. code-block:: python
    :linenos:
    :lineno-start: 1
    
    import geo_digital_tools as gdt  # Other packages are not shown

    # User input variables
    data_path=Path("./inputs")
    output_dir=Path("./outputs")
    sme_config_path = Path("configs/skippy_expert_config.json")  # Expert knowledge rules
    params_cfg_path = Path("configs/gdt_wapims_view_wells.json")  # Optional: For param harmonsing
    desurvey_cfg_path = Path("configs/gdt_wapims_survey.json")  # Optional: For desurvey

    las_files = list(data_path.rglob("*.las"))

Next, the SME config described in :ref:`sme_config` is loaded.

.. code-block:: python
    :linenos:
    :lineno-start: 11

    # Load configs provided above
    sme_config = json.loads(sme_config_path.read_text(encoding="utf-8"))

.. _load_wapims_data:

Then, if configured, the external database is queried for metadata updates to apply to the LAS file. See :ref:`config_db`.

.. code-block:: python
    :linenos:
    :lineno-start: 13

    params_df = load_wapims_data(params_cfg_path)  # Example if metadata database is configured.
    desurvey_df = None  # Example if no well survey database connection is available.

.. _logging_code:  

Next, the workflow initiates the Geo Digital Tools logging system. See :doc:`logging` for details.

.. code-block:: python
    :linenos:
    :lineno-start: 15

    logger = gdt.use_gdt_logging(
        name="cygnet_skippy",
        log_dir=output_dir,
        use_excepthook=True,
        gdtprocess_format="%(asctime)s: %(name)s:%(lineno)s | %(levelname)s | %(message)s",
    )

.. _workflow_code:  

Finally, inside a loop, it creates and executes a :ref:`process` for each file ...

.. code-block:: python
    :linenos:
    :lineno-start: 21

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

adds the :ref:`steps` ... 

.. code-block:: python
    :linenos:
    :lineno-start: 32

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
    :lineno-start: 44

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

SafeReadLas
^^^^^^^^^^^
Validates and reads LAS files with error handling.

HarmoniseParams
^^^^^^^^^^^^^^^
Standardises ~Well and ~Param metadata, optionally populate missing values using external database lookup.

HarmoniseCurves
^^^^^^^^^^^^^^^
Harmonises curve metadata and mnemonics.

.. _curvemergeing:

MergeCurves
^^^^^^^^^^^
Populates configured curves based on SME config.
When multiple indexed curves exist for the same measurement type (e.g., GR, GR:1, GR:2):

1. **Priority Order**:
   - If canonical name exists (e.g., ``GR``), use it directly
   - If only indexed variants exist (e.g., ``GR:1``, ``GR:2``), merge them using the first as base
2. **Gap Filling**: Missing values (nulls) in the base curve are filled from subsequent indexed curves using pandas ``combine_first()``
3. **Result**: A single consolidated curve per alias with maximum data coverage

This merging approach prioritises data completeness over quality and internal consistency.

ConvertUnits
^^^^^^^^^^^^
Adds UTM coordinates using LATI/LONG coordinates.

.. _desurvey:

DeSurvey
^^^^^^^^
Calculates cartesian wellpath using wellpathpy.

WritetoDatabase
^^^^^^^^^^^^^^^
Exports configured data to database.

.. _Extending:

Custom Steps
------------
Skippy is currently used to clean large volumes of LAS *metadata*, for integration of many wells in large scale studies.
No *data* validation steps are included, but these could be added to the pipeline.
For example, checking for anomalous values and missing values.
To do this, define a new ``Step`` subclass and include it at the end of the ``Process`` in ``__main__.py``.
The parent Step class is defined in GSWA's geo-digital-tools package.
A custom Step can be created by subclassing this, defining its functions, and executing them in the run() method. 
An example is shown below.

.. code-block:: python

    from geo_digital_tools import Step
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
            if all(check):
                self.input_ = input_
                self.global_cfg = global_cfg
                return True
            else:
                self.logger.warning(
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
                self.logger.info(
                    "KnownException:",
                    exc_info=True,
                    extra={
                        "process_": "Skippy",
                        "step_": type(self).__name__,
                        "input_": self.global_cfg["input_"].name,
                    },
                )
                return None
