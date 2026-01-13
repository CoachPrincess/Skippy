"""Common utility functions shared between processing steps."""

from __future__ import annotations

import datetime
import json
import logging
from pathlib import Path
from typing import Any

import gswa_atratus as gdt
import lasio
import pandas as pd

logger = logging.getLogger(__name__)


class SmeIssue(gdt.KnownException):
    pass


class DevIssue(gdt.KnownException):
    pass


class MnemonicIssue(SmeIssue):
    pass


def get_skippy_version() -> str:
    """Get Skippy version without circular import."""
    try:
        from importlib.metadata import version

        return version("gswa_skippy")
    except Exception:
        return "unknown"


def load_database_dataframe(db_cfg_path: str | None) -> pd.DataFrame | None:
    """Load data from an external database for filling and replacing existing values.

    This function connects to an external database and retrieves the data required
    for harmonisation. Column names in the returned DataFrames will match the
    mnemonics configured in the database configuration files.

    It should generalise to other databases, if the connection configs are updated for
    the other database structures.

    Args:
        db_cfg_path: Path to the database configuration file for external data.

    Returns:
        - DataFrame to use as source of truth during harmonisation (None if connection fails)
    """
    # Extract column mnemonics from configuration for parameter queries
    if db_cfg_path and Path(db_cfg_path).exists():
        mnemonics = json.loads(Path(db_cfg_path).read_text())["statement_configs"].get(
            "mnemonics"
        )

    try:
        # Establish connection to external database using GDT framework
        db_engine, db_metadata = gdt.connect(db_cfg_path)

        # Load and execute parameter harmonisation query
        statement = gdt.load_statement(db_cfg_path, db_engine, db_metadata)
        db_df = gdt.select(db_engine, statement, mnemonics=mnemonics)

    except:
        # Log connection failures and return None values to indicate failure
        logger.critical("Could not connect to databases.", exc_info=True)
        raise ValueError(
            "DB's were configured but could not be returned. Check network."
        )

    return db_df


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
        new_name = (
            (save_location / cfg["input_"].name).absolute().as_uri().replace("%20", "_")
        )
        Path(new_name[8:]).parent.mkdir(parents=True, exist_ok=True)
        if "This LAS file was harmonised by the Geological Survey" not in output.other:
            # Only add disclaimer once
            if output.other:
                # Only add line breaks if ~Output already has content
                output.other += "\n\n"
            output.other += (
                "# This LAS file was harmonised by the Geological Survey of Western Australia's Skippy tool.\n"
                "# Available online at https://github.com/Geological-Survey-of-Western-Australia/skippy/\n"
                f"# Skippy version: {get_skippy_version()}\n"
                f"# Processed at UTC: {datetime.datetime.now(datetime.timezone.utc)}"
            )
        output.write(
            new_name[8:],  # lasio doesn't support uri.
            version=2.0,
            wrap=False,  # Allows "fast" lasio reads in future
            mnemonics_header=True,  # Write header row above curves
        )

        logger.debug(f'Saved "{new_name}"')
    except Exception:
        logger.warning(f'Failed to write "{new_name}".', exc_info=True)


def convert_unit(
    item: lasio.HeaderItem | lasio.CurveItem,
    new_unit: str,
) -> tuple[lasio.HeaderItem | lasio.CurveItem, str]:
    """Custom unit conversion for non-depth curves and params."""
    # if item.mnemonic in ["CAL"]:
    #     raise SmeIssue(
    #         f"Units for [{item.mnemonic}] did not match. Was [{item.unit}], target is [{new_unit}]."
    #     ) from NotImplementedError("A unit conversion method needs to be implemented.")
    logger.warning(
        f"KnownException: Not attempting to convert [{item.unit}] to standard unit [{new_unit}] for [{item.mnemonic}]."
        " Non standard units will appear in output. Implement unit conversion.",
    )  # TODO implement unit conversion - probably using pint
    unit = item.unit
    return item, unit


# fmt: off
unit_aliases = {
    "m": ["m", "met", "meter", "meters", "metre", "metres"],
    "ft": ["ft", "f", "feet"],
    "gapi": ["gapi", "api"],
    "in": ["in", "inches", "ins", "inch"],
    "cm": ["cm", "centimeter", "centimetre", "cent", "centimeters", "centimetres"],
    "mm": ["mm", "millimeter", "millimetre", "milli", "millimeters", "millimetres"],
    "g/c3": ["g/c3", "gram/cm3", "g/cc", "g/cm", "g/cm3", "gm/c"],
    "us/ft": ["us/ft", "us/f", "microsecond/foot", "microsecond/ft", "microsec/ft"],
    "v/v": ["v/v", "vol/vol", "dec", "decp", "m3/m3", "frac", "unkn", "m3/m"],
    "%": ["%", "percent", "perc", "pu"],
    "cps": ["cps", "napi", "ls"],
    "B/E": ["b/e", "be", "b/el", "bme", "unkn", "unitless"],
    "ohmm": ["ohmm", "ohm-", "ohm", "ohm.m", "ohms", "ohm/m", "ohms/m"],
    "mV": ["mv", "m/mn"],
    "ppm": ["ppm", "parts/million"],
    "deg": ["deg", "degrees", "degree", "°"],
}
# fmt: on


def check_unit_needs_conversion(
    item: lasio.HeaderItem | lasio.CurveItem,
    new_unit: str,
) -> bool:
    """Check if the source unit matches configured target unit.

    If there is a mismatch, you will likely call convert_unit after this.
    """
    old_unit = item.unit.lower()

    if item.unit == "":
        # If we didn't have a unit originally, assume the best.
        return False
    if old_unit in unit_aliases[new_unit]:
        # Old unit is a known alias of the target alias.
        return False
    elif item.mnemonic in ["LATI", "LONG"]:
        # These units are safe to overwrite.
        return False
    elif item.mnemonic in ["STRT", "STOP", "STEP", "DEPTH"]:
        # Handled by convert_units.convert_depth_unit
        return False
    elif old_unit.strip().replace(".", "") == new_unit.lower():
        # If the cleaned unit matches, we're okay.
        return False
    else:
        # Unit mismatch, conversion is required.
        return True
