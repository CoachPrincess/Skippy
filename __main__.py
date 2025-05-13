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
from geo_digital_tools import cygnet
from tqdm import tqdm

import cygnet_skippy as skippy


def load_wapims_data():
    wapims_engine, wapims_metadata = gdt.connect(
        Path("configs/gdt_wapims_metadata.json")
    )
    wapims_meta_stmt = gdt.load_statement(
        Path("configs/gdt_wapims_metadata.json"), wapims_engine, wapims_metadata
    )
    wapims_survey_stmt = gdt.load_statement(
        Path("configs/gdt_wapims_survey.json"), wapims_engine, wapims_metadata
    )

    wapims_metadata_df = gdt.select(wapims_engine, wapims_meta_stmt)
    wapims_survey_df = gdt.select(wapims_engine, wapims_survey_stmt)
    return wapims_metadata_df, wapims_survey_df


if __name__ == "__main__":
    output_dir = Path("C:/workplace/projects/skippy/outputs")
    output_dir.mkdir(exist_ok=True, parents=True)

    logger = gdt.use_gdt_logging(
        name="cygnet_skippy",
        log_dir="C:/workplace/projects/skippy/outputs",
        use_excepthook=True,
    )

    sme_config_path = Path("configs/skippy_expert_config.json")
    sme_config = json.loads(sme_config_path.read_text())
    db_cfg_path = Path("configs/gdt_wapims_view_wells.json")
    db_config = json.loads(db_cfg_path.read_text())
    data_path = Path("C:/workplace/projects/skippy/test_LAS_files/1")
    data_files = list(data_path.rglob("*.las"))[:]
    data_file_batches = itertools.batched(data_files, 1024)

    # load data from wapims
    wapims_engine, wapims_metadata = gdt.connect(db_cfg_path)
    wapims_stmt = gdt.load_statement(db_cfg_path, wapims_engine, wapims_metadata)
    wapims_df = gdt.select(
        wapims_engine,
        wapims_stmt,
        mnemonics=db_config["statement_configs"]["mnemonics"]["VIEW_Wells"],
    )

    # define Steps
    step_0 = skippy.SafeReadLas("Step_0_File_Validation", save=True)
    step_1 = skippy.HarmoniseParams("Step_1_HarmoniseParams", save=True)
    step_2 = skippy.HarmoniseCurves("Step_2_MetaDataValidation", save=True)
    step_3 = skippy.MergeCurves("Step_3_CurveMerging", save=True)

    # Construct and run Cygnet Process for each file

    def concurrent_process(input_):
        """Perform Cynget using concurrent Futures."""
        skippy_process = cygnet.Process(
            "Skippy",
            input_=input_,
            expert_config=sme_config,
            output_dir=output_dir,
            database_df=wapims_df,
        )
        # logger.info(f'Processing "{_input.name}"')
        skippy_process.addstep(step=step_0)
        skippy_process.addstep(step=step_1)
        skippy_process.addstep(step=step_2)
        skippy_process.addstep(step=step_3)

        # Run Process
        result = skippy_process.start()
        if "end" not in skippy_process.step_history:
            logger.info(
                f'"{input_.name}" failed during: {list(skippy_process.step_history)[-1]}.'
                " Check Known Exceptions log file."
            )
        return result
        # tqdm.write(str(result))

    with tqdm(desc=f"Skippy Processing Single", total=len(data_files)) as pbar:
        for file in data_files:
            concurrent_process(file)
            pbar.update(1)
