"""Common utility functions shared between processing steps."""

from __future__ import annotations

import datetime
import json
import logging
from pathlib import Path
from typing import Any

import geo_digital_tools as gdt
import lasio
import pandas as pd

# To successfully build the API reference, removed the circular import: `import gswa_skippy as skippy`

logger = logging.getLogger(__name__)


def get_skippy_version() -> str:
    """Get Skippy version without circular import."""
    try:
        from importlib.metadata import version

        return version("gswa_skippy")
    except Exception:
        return "unknown"


def load_wapims_data(
    params_cfg_path: Path, desurvey_cfg_path: Path
) -> tuple[pd.DataFrame | None, pd.DataFrame | None]:
    """Load data from WAPIMS database for parameter harmonisation and desurvey calculations.

    This function connects to the WAPIMS (Western Australian Petroleum and Geothermal Information
    Management System) database and retrieves data required for parameter harmonisation
    and desurvey calculations. Column names in the returned DataFrames will match the
    mnemonics configured in the database configuration files.

    Args:
        params_cfg_path: Path to the database configuration file for parameter data.
        desurvey_cfg_path: Path to the database configuration file for desurvey data.

    Returns:
        A tuple containing two DataFrames:
        - Parameter DataFrame for harmonisation (None if connection fails)
        - Desurvey DataFrame for path calculations (None if connection fails)

    """
    # Extract column mnemonics from configuration for parameter queries
    mnemonics = json.loads(params_cfg_path.read_text())["statement_configs"][
        "mnemonics"
    ]

    try:
        # Establish connection to WAPIMS database using GDT framework
        wapims_engine, wapims_metadata = gdt.connect(params_cfg_path)

        # Load and execute parameter harmonisation query
        param_stmt = gdt.load_statement(params_cfg_path, wapims_engine, wapims_metadata)
        param_df = gdt.select(wapims_engine, param_stmt, mnemonics=mnemonics)

        # Load and execute desurvey data query
        desurvey_stmt = gdt.load_statement(
            desurvey_cfg_path, wapims_engine, wapims_metadata
        )
        desurvey_df = gdt.select(wapims_engine, desurvey_stmt)
    except:
        # Log connection failures and return None values to indicate failure
        logger.warning("Could not connect to databases.", exc_info=True)
        return None, None

    return param_df, desurvey_df


def save_las(output: lasio.LASFile, subdir: str, cfg: dict[str, Any]) -> None:
    """Save processed LAS file to the configured output directory structure.

    This function saves a LAS file to a subdirectory within the configured output
    directory, preserving the original filename while adding processing metadata.
    The function also adds Skippy processing information to the LAS file header.

    Args:
        output: The processed LAS file object to be saved.
        subdir: Subdirectory name within the output directory (typically step name).
        cfg: Global configuration dictionary containing output directory path and
            input file information.

    Note:
        The function automatically adds processing metadata to the ~Other section
        including Skippy version and processing timestamp. File paths with spaces
        are handled by replacing URI-encoded spaces with underscores.

    Raises:
        Exception: Logs warning if file write operation fails.
    """
    try:
        save_location = Path(cfg["output_dir"]) / subdir
        save_location.mkdir(parents=True, exist_ok=True)
        new_name = (
            (save_location / cfg["input_"].name).absolute().as_uri().replace("%20", "_")
        )
        if "This LAS file was harmonised by the Geological Survey" not in output.other:
            if output.other:
                output.other += "\n\n"  # Only add line breaks if ~Output already exists
            output.other += (
                "# This LAS file was harmonised by the Geological Survey of Western Australia's Skippy tool.\n"
                f"# Skippy version: {get_skippy_version()}\n"
                f"# Processed at UTC: {datetime.datetime.now(datetime.timezone.utc)}"
            )
        output.write(new_name[8:], version=2.0)  # lasio doesn't support uri.

        logger.debug(f'Saved "{new_name}"')
    except Exception:
        logger.warning(f'Failed to write "{new_name}".', exc_info=True)
