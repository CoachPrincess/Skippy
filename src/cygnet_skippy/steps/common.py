"""Common utility functions shared between processing steps."""

import datetime
import logging
from pathlib import Path

import geo_digital_tools as gdt
import lasio

import cygnet_skippy as skippy

logger = logging.getLogger(__name__)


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
