"""
This script executes skippy harmonisation as a one shot.

This executes in the following stages:
 - load relevant data from wapims
 - builds a "skippy" database 
 - harmonises the data
 - populates the tables

It can also optionally save each processing step.
To locally exported las files.

"""

import json
from pathlib import Path
from tqdm import tqdm

import cygnet_skippy as skippy
import geo_digital_tools as gdt
from geo_digital_tools import cygnet


def load_wapims_data():
    wapims_engine, wapims_metadata = gdt.connect(
        Path("configs\gdt_wapims_metadata.json")
    )
    wapims_meta_stm = gdt.load_statement(
        Path("configs\gdt_wapims_metadata.json"), wapims_engine, wapims_metadata
    )
    wapims_survey_stm = gdt.load_statement(
        Path("configs\gdt_wapims_survey.json"), wapims_engine, wapims_metadata
    )

    wapims_metadata_df = gdt.select(wapims_engine, wapims_meta_stm)
    wapims_survey_df = gdt.select(wapims_engine, wapims_survey_stm)
    return wapims_metadata_df, wapims_survey_df


if __name__ == "__main__":
    # load data from wapims
    config_path = Path(r"configs\skippy_expert_config.json")
    data_path = Path(r"C:\workplace\data\skippy_data\las_files\1")

    # setup out inputs
    expert_config = json.load(open(config_path))
    data_files = list(data_path.rglob("*.las"))[:10]
    # wapims_metadata_df, wapims_survey_df = load_wapims_data()

    # define our steps
    step_0 = skippy.SafeReadLas("Step_0_File_Validation", save=True)
    step_1 = skippy.MetaDataCorrection("Step_1_MetaDataValidation", save=True)
    step_2 = skippy.MergeCurves("Step_2_CurveMerging", save=True)

    # define our process and porvide globals
    for file in tqdm(data_files):
        my_run = cygnet.Process(
            "Skippy",
            input_=file,
            expert_config=expert_config,
        )
        my_run.addstep(step=step_0)
        my_run.addstep(step=step_1)
        my_run.addstep(step=step_2)
        result = my_run.run()
        print(result)
