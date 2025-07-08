"""Manage and execute the Skippy harmonisation Cygnet.

This executes in the following stages:
 - load relevant data from wapims
 - builds a "skippy" database
 - harmonises the data
 - populates the tables

It can also optionally save the output of each processing step to a local las file.
"""

import itertools
import json
from pathlib import Path

import geo_digital_tools as gdt
import pandas as pd
from geo_digital_tools import cygnet
from tqdm import tqdm

import cygnet_skippy as skippy


def load_wapims_data(
    params_cfg_path: Path, desurvey_cfg_path: Path
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load data from WAPIMS.

    These are currently for Parameter harmonisation, and desurvey calculation.
    """
    mnemonics = json.loads(params_cfg_path.read_text())["statement_configs"][
        "mnemonics"
    ]

    wapims_engine, wapims_metadata = gdt.connect(params_cfg_path)

    param_stmt = gdt.load_statement(params_cfg_path, wapims_engine, wapims_metadata)
    param_df = gdt.select(wapims_engine, param_stmt, mnemonics=mnemonics)
    # # TODO add these from a config file and design transform function to populate
    param_df = param_df.assign(**{"YCOORD": "NOTCONFIGURED", "XCOORD": "NOTCONFIGURED"})

    desurvey_stmt = gdt.load_statement(
        desurvey_cfg_path, wapims_engine, wapims_metadata
    )
    desurvey_df = gdt.select(wapims_engine, desurvey_stmt)

    return param_df, desurvey_df


if __name__ == "__main__":
    output_dir = Path("C:/workplace/projects/skippy/outputs")
    output_dir.mkdir(exist_ok=True, parents=True)

    logger = gdt.use_gdt_logging(
        name="cygnet_skippy",
        log_dir="C:/workplace/projects/skippy/outputs",
        use_excepthook=True,
        gdtprocess_format="%(asctime)s: %(name)s:%(lineno)s | %(levelname)s | %(message)s",
    )

    # Construct and run Cygnet Process for each file
    params_cfg_path = Path("configs/gdt_wapims_view_wells.json")  # For param harm
    desurvey_cfg_path = Path("configs/gdt_wapims_survey.json")  # For desurvey
    params_df, desurvey_df = load_wapims_data(params_cfg_path, desurvey_cfg_path)

    sme_config_path = Path("configs/skippy_expert_config.json")
    sme_config = json.loads(sme_config_path.read_text())
    data_path = Path("C:/workplace/projects/skippy/test_LAS_files/1")
    data_files = list(data_path.rglob("*.las"))
    data_file_batches = itertools.batched(data_files, 1024)

    # define Steps
    step_0 = skippy.SafeReadLas("Step_0_File_Validation", save=True)
    step_1 = skippy.HarmoniseParams("Step_1_HarmoniseParams", save=True)
    step_2 = skippy.HarmoniseCurves("Step_2_MetaDataValidation", save=True)
    step_3 = skippy.MergeCurves("Step_3_CurveMerging", save=True)
    step_4 = skippy.DeSurvey("Step_5_Desurvey", save=True)
    step_5 = skippy.WritetoDatabase("Step_5_DB_Load")

    def concurrent_process(input_):
        """Perform Cynget using concurrent Futures."""
        skippy_process = cygnet.Process(
            "Skippy",
            input_=input_,
            expert_config=sme_config,
            output_dir=output_dir,
            database_df=params_df,
            survey_df=desurvey_df,
            logger=logger,
        )
        # logger.info(f'Processing "{_input.name}"')
        skippy_process.addstep(step=step_0)
        skippy_process.addstep(step=step_1)
        skippy_process.addstep(step=step_2)
        skippy_process.addstep(step=step_3)
        skippy_process.addstep(step=step_4)
        skippy_process.addstep(step=step_5)

        # Run Process
        result = skippy_process.start()
        if "end" not in skippy_process.step_history:
            logger.info(
                f'"{input_.name}" failed during:'
                f" {list(skippy_process.step_history)[-1]}."
                " Check KnownException log file."
            )
        else:
            logger.info(f"Processed {input_.name} without error!")
        return result
        # tqdm.write(str(result))

    with tqdm(desc=f"Skippy Processing Single", total=len(data_files)) as pbar:
        for file in data_files:
            concurrent_process(file)
            pbar.update(1)
