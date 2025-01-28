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

import cygnet_skippy as skippy
import geo_digital_tools as gdt


def load_wapims_data():
    wapims_engine, wapims_metadata = gdt.connect(
        Path("configs\gdt_wapims_metadata.json")
    )
    meta_cd, meta_jl, meta_a = gdt.load_statement_config(
        Path("configs\gdt_wapims_metadata.json")
    )

    gdt_wapims_meta = gdt.statement_builder(
        wapims_engine, wapims_metadata, meta_cd, meta_jl, meta_a
    )

    survey_cd, survey_jl, survey_a = gdt.load_statement_config(
        Path("configs\gdt_wapims_survey.json")
    )
    gdt_wapims_survey = gdt.statement_builder(
        wapims_engine, wapims_metadata, survey_cd, survey_jl, survey_a
    )

    wapims_metadata_df = gdt.select(wapims_engine, gdt_wapims_meta)
    wapims_survey_df = gdt.select(wapims_engine, gdt_wapims_survey)
    return wapims_metadata_df, wapims_survey_df


if __name__ == "__main__":
    # load data from wapims
    wapims_metadata_df, wapims_survey_df = load_wapims_data()

    print("Proceessing Success")
