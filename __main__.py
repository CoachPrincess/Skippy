"""Manage and execute the Skippy harmonisation Cygnet.

This executes a 7-stage processing pipeline:
 - Step 0: SafeReadLas - File validation and safe LAS reading
 - Step 1: HarmoniseParams - Parameter standardization using external database
 - Step 2: HarmoniseCurves - Curve metadata harmonisation and cleanup
 - Step 3: MergeCurves - Merge overlapping curves based on quality
 - Step 4: ConvertUnits - Coordinate conversion (lat/lon to UTM)
 - Step 5: DeSurvey - 3D well path calculation using deviation survey
 - Step 6: WritetoDatabase - Write processed data to SQLite database

It can also optionally save the output of each processing step to a local las file.
"""

import itertools
import json
from pathlib import Path

import gswa_atratus as atratus
from gswa_atratus import cygnet
from tqdm import tqdm

import gswa_skippy as skippy
from gswa_skippy.steps.common import load_database_dataframe


if __name__ == "__main__":
    # Load Expert Configuration and Input Data
    sme_config_path = Path("configs/skippy_expert_config.json")
    sme_config: dict[str] = json.loads(sme_config_path.read_text(encoding="utf-8"))

    program_settings: dict = sme_config.get("program_settings", None)
    if not program_settings:
        raise ValueError(
            "SME config did not contain program settings. "
            "Please configure your data paths."
        )
    data_path = Path(program_settings["data_path"])
    output_dir = Path(program_settings["output_dir"])
    params_cfg_path = program_settings.get("params_cfg_path")  # For param harmonsing
    desurvey_cfg_path = program_settings.get("desurvey_cfg_path")  # For desurvey

    if not data_path.exists():
        raise FileNotFoundError(
            "Please configure data_path to your files in an accessible location."
        )
    output_dir.mkdir(exist_ok=True, parents=True)

    # Configure standard logging
    logger = atratus.use_gdt_logging(
        name="gswa_skippy",
        log_dir=output_dir,
        use_excepthook=True,
        gdtprocess_format="%(asctime)s: %(name)s:%(lineno)s | %(levelname)s | %(message)s",
    )

    # Load dataframes populated with data from external databases
    params_df = load_database_dataframe(params_cfg_path)
    desurvey_df = load_database_dataframe(desurvey_cfg_path)

    # Load files in input data path
    data_files = list(data_path.rglob("*.las"))
    data_file_batches = itertools.batched(data_files, 1024)

    # Define Processing Steps
    step_0 = skippy.SafeReadLas("Step_0_File_Validation", save=True)
    step_1 = skippy.HarmoniseParams("Step_1_HarmoniseParams", save=True)
    step_2 = skippy.HarmoniseCurves("Step_2_MetaDataValidation", save=True)
    step_3 = skippy.MergeCurves("Step_3_CurveMerging", save=True)
    step_4 = skippy.ConvertUnits("Step_4_CalculateUnits", save=True)
    step_5 = skippy.DeSurvey("Step_5_Desurvey", save=True)
    step_6 = skippy.WritetoDatabase("Step_6_DB_Load")

    def concurrent_process(input_: Path) -> object:
        """Process a single LAS file through the complete 7-stage pipeline.

        This function initialises a Cygnet Process with all required configurations,
        adds the 7 processing steps in sequence, executes the pipeline, and logs
        the results. It handles both successful completion and failure scenarios.

        Args:
            input_: Path to the LAS file to process.

        Returns:
            Result of the processing pipeline execution, as returned by
            ``skippy_process.start()``.

        Raises:
            Exception: Any exception raised by individual processing steps.
            These are logged but not re-raised by this function.
        """
        # Initialise the Cygnet Process with all required configurations
        skippy_process = cygnet.Process(
            "Skippy",
            input_=input_,
            expert_config=sme_config,
            output_dir=output_dir,
            database_df=params_df,  # External parameter database
            survey_df=desurvey_df,  # External survey database
            logger=logger,
        )

        # Add all 7 processing steps in sequence
        skippy_process.addstep(step_0)  # File validation
        skippy_process.addstep(step_1)  # Parameter harmonisation
        skippy_process.addstep(step_2)  # Curve harmonisation
        skippy_process.addstep(step_3)  # Curve merging
        skippy_process.addstep(step_4)  # Unit conversion
        skippy_process.addstep(step_5)  # Desurvey calculation
        skippy_process.addstep(step_6)  # Database write

        # Execute the complete processing pipeline
        result = skippy_process.start()

        # Log processing results and handle failures
        if "end" not in skippy_process.step_history:
            # Processing failed - log the failure point
            logger.info(
                f'"{input_.name}" failed during:'
                f" {list(skippy_process.step_history)[-1]}."
                " Check Known Exceptions log file."
            )
        else:
            # Processing completed successfully
            logger.info(f'"{input_.name}" completed without error.')
        return result
        # tqdm.write(str(result))

    # Execute Processing Pipeline
    with tqdm(desc="Skippy Processing Single", total=len(data_files)) as pbar:
        for file in data_files:
            concurrent_process(file)
            pbar.update(1)
