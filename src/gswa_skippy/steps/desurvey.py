"""Define the Step to use minimum curvature to calculate well path."""

from __future__ import annotations

import logging
from typing import Any

import lasio
import numpy as np
import pandas as pd
import wellpathpy as wp
from gswa_atratus.cygnet import Step

from gswa_skippy.steps.common import save_las

logger = logging.getLogger(__name__)


def calculate_path(las: lasio.LASFile, survey_df: pd.DataFrame) -> lasio.LASFile:
    """Add Cartesian coord X, Y, Z curves to ``input_`` lasfile.

    Calculates 3D well path using minimum curvature method based on survey data
    (measured depth, inclination, azimuth). Adds calculated X_LOC, Y_LOC, Z_LOC
    curves to the LAS file for spatial analysis and visualization.

    Args:
        las: LAS file containing DEPTH curve and well header with UWI and coordinates.
        survey_df: DataFrame with survey data containing columns: BoreholeId, MD,
            Inclination, Azimuth for deviation calculations.

    Returns:
        Modified LAS file with added X_LOC, Y_LOC, Z_LOC spatial coordinate curves.

    Note:
        Uses wellpathpy minimum curvature algorithm and pads arrays with NaN values
        if survey data doesn't cover the full depth range. Datum elevation is
        extracted from the LAS DATUM parameter, defaulting to 0.0 if not found.
    """
    # Extract depth array from LAS file and get well identifier
    las_depths = las.curves["DEPTH"].data
    num_depths = len(las_depths)
    uwi_from_las = las.well.UWI.value
    # Filter survey data for this specific well and sort by measured depth
    survey_df = survey_df[survey_df["BoreholeId"] == uwi_from_las].sort_values("MD")

    # Create deviation object and calculate well path using minimum curvature method
    wp_dev = wp.deviation(
        survey_df["MD"], survey_df["Inclination"], survey_df["Azimuth"]
    )
    out = wp_dev.minimum_curvature()

    # Transform coordinates to well head reference system
    # FIXME think more about what CRS we should use - options include:
    # gdat = las.params.GDAT
    # datum = las.params.DATUM
    # TODO reproject geographic to projected CRS in earlier step and use XCOORD/YCOORD

    # Apply wellhead surface coordinates to transform path to real-world position
    out = out.to_wellhead(
        surface_northing=float(las.well.YCOORD.value),
        surface_easting=float(las.well.XCOORD.value),
    )
    # Extract datum elevation for TVDSS (True Vertical Depth Sub-Sea) calculations
    # TODO: Populate this value and double check result
    datum_elevation = las.params.get(las.params.get("DATUM").value).value
    datum_elevation = float(datum_elevation or 0)  # TODO confirm if 0 is appropriate
    out = out.to_tvdss(datum_elevation=datum_elevation)
    # Create descriptive text for curve descriptions based on datum availability
    if datum_elevation == 0:
        add_descr = " No Datum was found, so reference point is 0.0."
    else:
        add_descr = ""
    # Resample calculated path to match LAS file depth points
    # Note that intellisense will point to the wrong "resample" method here. Check minimum_curvature.resample.
    resampled = out.resample(las_depths)
    # Extract spatial coordinates from resampled path
    x = resampled.easting
    y = resampled.northing
    z = resampled.depth

    # Handle array length mismatches by padding with NaN values
    # FIXME Confirm properly indexed after padding - identify why this mismatch occurs
    if len(x) != num_depths:
        x = np.pad(x, (0, num_depths - len(x)), constant_values=np.nan)
    if len(y) != num_depths:
        y = np.pad(y, (0, num_depths - len(y)), constant_values=np.nan)
    if len(z) != num_depths:
        z = np.pad(z, (0, num_depths - len(z)), constant_values=np.nan)

    # extract the arrays of the x,y,z coords and add them to the curves section
    las.append_curve(
        "X_LOC",
        data=x,
        unit="m",
        descr=f"Cartesian depth point in X, calculated by Skippy{add_descr}",
    )
    las.append_curve(
        "Y_LOC",
        data=y,
        unit="m",
        descr=f"Cartesian depth point in Y, calculated by Skippy{add_descr}",
    )
    las.append_curve(
        "Z_LOC",
        data=z,
        unit="m",
        descr=f"Cartesian depth point in Z, calculated by Skippy{add_descr}",
    )

    return las


class DeSurvey(Step):
    """Calculate 3D well path using minimum curvature deviation survey method.

    This processing step uses wellpathpy's minimum curvature algorithm to calculate
    the precise 3D path of the drillhole through the subsurface. It transforms
    survey data (measured depth, inclination, azimuth) into Cartesian coordinates
    relative to the wellhead position.

    The calculated X_LOC, Y_LOC, Z_LOC curves enable spatial analysis, geological
    modeling, and visualization of the well trajectory in 3D space.

    Attributes:
        input_: LAS file object containing logging data and well header information.
        global_cfg: Global configuration dictionary containing survey data and settings.
    """

    def canhandle(self, input_: lasio.LASFile, global_cfg: dict[str, Any]) -> bool:
        """Validate requirements for desurvey processing.

        Checks that all necessary components are available for 3D path calculation:
        valid LAS file, non-empty UWI, loaded survey DataFrame, and survey data
        for the specific well.

        Args:
            input_: LAS file object to validate for desurvey processing.
            global_cfg: Global configuration dictionary containing survey_df and
                other processing parameters.

        Returns:
            True if all requirements are met, False otherwise.

        Note:
            Logs detailed information about failed checks to assist with debugging
            when processing cannot proceed.
        """
        # Extract UWI from LAS file and filter survey data for this well
        # TODO confirm behaviour if file UWI empty
        survey_df = global_cfg["survey_df"]
        well_survey_df = survey_df[
            survey_df["BoreholeId"] == input_.well.get("UWI").value
        ]

        check = {
            "Input is valid": isinstance(input_, lasio.LASFile),
            "Survey data loaded": isinstance(global_cfg.get("survey_df"), pd.DataFrame),
            "LASFile has UWI": input_.well.get("UWI").value != "",
            "Survey database contains matching borehole UWI": len(well_survey_df) > 0,
            "LASFile has DATUM": input_.params.get("DATUM").value != "",
        }

        if all(check.values()):
            self.input_ = input_
            self.global_cfg = global_cfg
            return True
        else:
            self.logger.critical(
                "KnownException: %s did not pass input checks [%s] for file %s",
                type(self).__name__,
                check,
                global_cfg["input_"].name,
            )
            return False

    def run(self) -> lasio.LASFile | None:
        """Calculate the 3D well path and add spatial coordinate curves.

        Executes the minimum curvature calculation using survey data to determine
        the precise 3D trajectory of the well. Adds X_LOC, Y_LOC, Z_LOC curves
        to the LAS file for downstream spatial analysis.

        Returns:
            Modified LAS file with added spatial coordinate curves, or None if
            processing fails due to survey data issues or calculation errors.

        Note:
            All exceptions during processing are logged with full context including
            step name, input filename, and error details for troubleshooting.
        """
        try:
            # Calculate 3D well path and add spatial coordinate curves to LAS file
            las = calculate_path(self.input_, self.global_cfg["survey_df"])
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
        """Save the processed LAS file with calculated spatial coordinates.

        Saves the LAS file containing the original logging data plus the newly
        calculated X_LOC, Y_LOC, Z_LOC spatial coordinate curves to the configured
        output directory.
        """
        # Save LAS file with spatial coordinates to output directory
        save_las(self.output, self.name, self.global_cfg)
