"""Common utility functions shared between processing steps."""

import datetime
import json
import logging
from pathlib import Path

import geo_digital_tools as gdt
import lasio
import pandas as pd

import cygnet_skippy as skippy

logger = logging.getLogger(__name__)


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


def save_las(output: lasio.LASFile, subdir: str, cfg: dict):
    """Save output lasfile to configured /subdir/input_.name file."""
    try:
        save_location = Path(cfg["output_dir"]) / subdir
        save_location.mkdir(parents=True, exist_ok=True)
        new_name = (
            (save_location / cfg["input_"].name).absolute().as_uri().replace("%20", "_")
        )
        if "This LAS file was harmonised by the Geological Survey" not in output.other:
            output.other += (
                "\n\n# This LAS file was harmonised by the Geological Survey of Western Australia's Skippy tool.\n"
                f"# Skippy version: {skippy.__version__}\n"
                f"# Processed at UTC: {datetime.datetime.now(datetime.timezone.utc)}"
            )
        output.write(new_name[8:], version=2.0)  # lasio doesn't support uri.

        logger.debug(f'Saved "{new_name}"')
    except Exception:
        logger.warning(f'Failed to write "{new_name}".', exc_info=True)
