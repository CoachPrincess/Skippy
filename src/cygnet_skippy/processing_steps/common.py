"""Common utility functions shared between processing steps."""

from pathlib import Path

import geo_digital_tools as gdt
import lasio
import logging

logger = logging.getLogger(__name__)


def save_las(output: lasio.LASFile, subdir: str, cfg: dict):
    """Save output lasfile to configured /subdir/input_.name file."""
    try:
        save_location = Path(cfg["expert_config"]["save_location"]) / subdir
        save_location.mkdir(parents=True, exist_ok=True)
        new_name = (save_location / cfg["input_"].name).as_uri().replace("%20", "_")
        output.write(new_name[8:], version=2.0)  # lasio doesn't support uri.
        logger.debug(f'Saved "{new_name}"')
    except Exception:
        logger.warning(f'Failed to write "{new_name}".', exc_info=True)
