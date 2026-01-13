"""Curve merging and consolidation module.

This module provides functionality for merging and consolidating curves from multiple
logging runs in LAS files as part of the Skippy petrophysical data processing pipeline.
"""

from __future__ import annotations

import logging
import re
from typing import Any

import lasio
import pandas as pd
from gswa_atratus.cygnet import Step

from gswa_skippy.steps.common import save_las

logger = logging.getLogger(__name__)


def _merge_curve_indices(las_df: pd.DataFrame, indexed_curves: list[str]) -> pd.Series:
    """Merge indexed curve variants by filling missing values from lower-ranked curves.

    Combines multiple curve variants (e.g., "GR", "GR:1", "GR:2") from different
    logging runs by using the first curve as primary and filling its gaps with
    data from subsequent curves. This preserves the best available data at each
    depth point.

    Args:
        las_df: LAS file DataFrame containing related curves with numeric indices.
        indexed_curves: List of column names for curves to merge. First element
            is the primary curve, subsequent elements fill gaps in priority order.

    Returns:
        Merged pandas Series with missing values from the primary curve filled
        using data from indexed variants in order of preference.

    Example:
        indexed_curves = ['GR', 'GR:1', 'GR:2']
        Result: 'GR' values, with gaps filled by 'GR:1', then remaining gaps by 'GR:2'

    Note:
        Uses pandas combine_first() which preserves non-NaN values from the
        primary series and fills NaN positions from subsequent series.
    """
    merged_column = las_df[indexed_curves[0]].astype("float64")
    # the result of this loop is a single updated column with the curve_parent as the string
    for curve in indexed_curves[1:]:
        merged_column = merged_column.combine_first(las_df[curve])

    return merged_column


def correct_curves(las: lasio.LASFile, config: dict[str, Any]) -> lasio.LASFile:
    """Delete redundant curves in LAS File, but preserve the best available curve data at each depth.

    Curves that should be kept are those that contain the highest quality information,
    as defined by the config. If information is missing in the higher quality curve
    but available in lower ranked curves, it is copied into the returned curves.

    Args:
        las: Input LASfile
        config: Configuration for correction process. Must contain ["Sections"]["Curve_alias"] field.

    Returns:
        LASfile containing best available quality curve data.
    """
    # Extract curve alias configuration and prepare DataFrame
    alias_config: dict[str] = config["Sections"]["Curve_alias"]
    # Create deep copy to avoid modifying original LAS data
    las_df = las.df().copy(deep=True)
    index_name = las_df.index.name  # Index name should be "DEPTH" by now
    las_df.reset_index(inplace=True)  # Convert index to column for processing
    cols = las_df.columns.tolist()
    # Normalize all column names to uppercase for case-insensitive matching
    las_df.columns = [name.upper() for name in cols]

    final_columns: list[pd.Series] = []
    for preferred_alias in alias_config.keys():
        preferred_alias = preferred_alias.upper()
        # Build regex pattern to match indexed variants of the curve
        # Matches: "GR", "GR:1", "GR-2", "GR_3", etc.
        re_string = "^" + re.escape(preferred_alias) + r"[:\-_]?[0-9]+$"
        p = re.compile(re_string)

        # TODO: Verify indexed_curves are in correct priority order
        # Find all indexed variants (e.g., "GR:1", "GR-2") excluding base name
        indexed_curves: list[str] = [
            c for c in cols if c != preferred_alias and p.match(c)
        ]

        if preferred_alias in cols:
            # Case 1: Preferred curve already exists, use it directly
            # e.g., cols = ["DEPTH", "DEPTH:01"] -> use "DEPTH", ignore "DEPTH:01"
            selected_col = las_df[preferred_alias]
            final_columns.append(selected_col)
        elif preferred_alias not in cols and len(indexed_curves) > 1:
            # Case 2: Multiple indexed variants exist, merge them
            # e.g., cols = ["DEPTH:01", "DEPTH-2"] -> merge into "DEPTH"
            merged_column = _merge_curve_indices(las_df, indexed_curves)
            merged_column.rename(preferred_alias, inplace=True)
            final_columns.append(merged_column)
        elif preferred_alias not in cols and len(indexed_curves) == 1:
            # Case 3: Single indexed variant exists, rename it to preferred alias
            # e.g., cols = ["DEPTH:01"] -> rename to "DEPTH"
            # TODO: Could this be handled implicitly in _merge_curve_indices?
            selected_col = las_df[indexed_curves[0]]
            selected_col.rename(preferred_alias, inplace=True)
            final_columns.append(selected_col)
        else:
            # Case 4: No data exists for this curve in the LAS file
            pass

    result_df = pd.concat(final_columns, axis=1)
    names = list(result_df.columns)  # Wrangle Depth unit/descr into df for las
    result_df.set_index(index_name, inplace=True)

    # Delete all Curves in the LAS file so we can restore only those configured above.
    # This also sorts by ordering of curves in expert_config alias_config.
    # However, loses descr and unit - so we store them temporarily
    metadata_store = {}
    for curve in las.curves[:]:
        metadata_store[curve.mnemonic] = {"descr": curve.descr, "unit": curve.unit}
        las.delete_curve(curve.mnemonic)

    # Insert the corrected curves
    las.set_data_from_df(result_df, names=names, truncate=False)

    # Restore descr and unit
    for curve in las.curves[:]:
        curve.descr = metadata_store[curve.mnemonic]["descr"]
        curve.unit = metadata_store[curve.mnemonic]["unit"]

    if len(las.curves) == 0:
        raise Exception(
            "All curves in LAS file were removed - were they all unconfigured?"
        )

    return las


class MergeCurves(Step):
    """Merge and consolidate indexed curve variants from multiple logging runs.

    This processing step handles curves that appear with numeric indices
    (e.g., "GR", "GR:1", "GR:2") from multiple logging runs. It intelligently
    merges these variants to create a single consolidated curve for each
    measurement type, preserving the best available data at each depth.

    The merging process:
    1. Identifies indexed curve variants using regex patterns
    2. Selects or merges curves based on availability and preference
    3. Removes redundant indexed variants
    4. Preserves curve metadata (units, descriptions)

    Attributes:
        input_: LAS file object potentially containing indexed curve variants.
        global_cfg: Global configuration containing curve alias mappings.
    """

    def canhandle(self, input_: lasio.LASFile, global_cfg: dict[str, Any]) -> bool:
        """Validate input requirements for curve merging.

        Ensures the input is a valid LAS file and that expert configuration
        contains the required Curve_alias mapping for identifying and merging
        indexed curve variants.

        Args:
            input_: LAS file object to validate for curve merging.
            global_cfg: Global configuration dictionary that must contain
                expert_config with Sections and Curve_alias mappings.

        Returns:
            True if input can be processed, False otherwise.

        Note:
            Logs detailed information about failed checks to assist with debugging
            when processing cannot proceed.
        """
        check = {
            "Input is valid": isinstance(input_, lasio.LASFile),
            "Config exists": "expert_config" in global_cfg.keys()
            and "Curve_alias" in global_cfg["expert_config"]["Sections"],
        }

        if all(check.values()):
            self.input_ = input_
            self.global_cfg = global_cfg
            return True
        else:
            self.logger.critical(
                f"KnownException: {type(self).__name__} failed check [{check}].",
                exc_info=True,
                extra={
                    "process_": "Skippy",
                    "step_": type(self).__name__,
                    "input_": global_cfg["input_"].name,
                },
            )
            return False

    def run(self) -> lasio.LASFile | None:
        """Execute curve merging workflow to consolidate indexed variants.

        Identifies and merges indexed curve variants to create consolidated
        curves that preserve the best available data at each depth point.
        The merged curves maintain metadata (units, descriptions) from the
        original curves.

        Returns:
            LAS file with merged curves and indexed variants removed, or None
            if processing fails due to configuration or data issues.

        Note:
            All exceptions are logged with full context including step name,
            input filename, and error details for debugging.
        """
        try:
            las = correct_curves(self.input_, self.global_cfg["expert_config"])
            return las
        except Exception as exc:
            self.logger.warning(
                "KnownException:",
                exc_info=True,
                extra={
                    "process_": "Skippy",
                    "step_": type(self).__name__,
                    "input_": self.global_cfg["input_"].name,
                },
            )
            return None

    def save_method(self) -> None:
        """Save the LAS file with merged and consolidated curves.

        Saves the processed LAS file containing merged curves with indexed
        variants removed to the configured output directory using the standard
        save_las function.
        """
        save_las(self.output, self.name, self.global_cfg)
