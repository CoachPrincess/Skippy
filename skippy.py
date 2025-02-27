"""Manage and execute the Skippy harmonisation Cygnet.

This executes in the following stages:
 - load relevant data from wapims
 - builds a "skippy" database
 - harmonises the data
 - populates the tables

It can also optionally save the output of each processing step to a local las file.
"""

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
    config_path = Path("configs/skippy_expert_config.json")
    expert_config = json.loads(config_path.read_text())
    data_path = Path("C:/workplace/projects/skippy/test_LAS_files/1")
    data_files = list(data_path.rglob("*.las"))[:10]

    # load data from wapims
    # wapims_metadata_df, wapims_survey_df = load_wapims_data()

    # define Steps
    step_0 = skippy.SafeReadLas("Step_0_File_Validation", save=True)
    step_1 = skippy.MetaDataCorrection("Step_1_MetaDataValidation", save=True)
    step_2 = skippy.MergeCurves("Step_2_CurveMerging", save=True)

    # Construct and run Cygnet Process for each file
    for file in tqdm(data_files):
        skippy_process = cygnet.Process(
            "Skippy",
            input_=file,
            expert_config=expert_config,
        )
        gdt.KnownException(f"Processing '{file.name}'")
        skippy_process.addstep(step=step_0)
        skippy_process.addstep(step=step_1)
        skippy_process.addstep(step=step_2)

        # Run Process
        result = skippy_process.start()
        # tqdm.write(str(result))
