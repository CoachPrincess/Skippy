"""Define the Step to use minimum curvature to calculate well path."""

import logging

import lasio
import numpy as np
import pandas as pd
import wellpathpy as wp
from geo_digital_tools.cygnet import Step

from cygnet_skippy.steps.common import save_las

logger = logging.getLogger(__name__)


def calculate_path(las: lasio.LASFile, survey_df: pd.DataFrame) -> lasio.LASFile:
    """Add Cartesian coord X, Y, Z curves to input_ lasfile."""
    # pull data out of the curve
    las_depths = las.curves["DEPTH"].data
    num_depths = len(las_depths)
    uwi_from_las = las.well.UWI.value
    survey_df = survey_df[survey_df["BoreholeId"] == uwi_from_las].sort_values("MD")

    # fit the curve and resample based on depths in the las
    wp_dev = wp.deviation(
        survey_df["MD"], survey_df["Inclination"], survey_df["Azimuth"]
    )
    out = wp_dev.minimum_curvature()

    # FIXME think more about what CRS we should use - options include:
    # gdat = las.params.GDAT
    # datum = las.params.DATUM
    # TODO reproject geographic to projected CRS in earlier step and use XCOORD/YCOORD

    out = out.to_wellhead(
        surface_northing=float(las.well.XCOORD.value),
        surface_easting=float(las.well.YCOORD.value),
    )
    # TODO: Populate this value and double check result
    datum_elevation = las.params.get(las.params.get("DATUM").value).value
    datum_elevation = float(datum_elevation or 0)  # TODO confirm if 0 is appropriate
    out = out.to_tvdss(datum_elevation=datum_elevation)
    if datum_elevation == 0:
        add_descr = " No Datum was found, so reference point is 0.0."
    else:
        add_descr = ""
    # Note that intellisense will point to the wrong "resample" method here. Check minimum_curvature.resample.
    resampled = out.resample(las_depths)
    x = resampled.northing
    y = resampled.easting
    z = resampled.depth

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
    """Use wellpathpy minimum curvature to calculate the path of the drillhole through the subsurface."""

    def canhandle(self, input_: lasio.LASFile, global_cfg: dict) -> bool:
        """Confirm that the requirements for Desurvey exist for this LASfile.

        Desurvey requires a LAS file, 'survey_df' config key, and for there to
        be values in survey_df associated with the lasobject.
        """
        # TODO confirm behaviour if file UWI empty
        uwi_from_las = input_.well.UWI.value
        survey_df = global_cfg["survey_df"]
        well_survey_df = survey_df[survey_df["BoreholeId"] == uwi_from_las]

        check = {
            "Input is valid": isinstance(input_, lasio.LASFile),
            "LASFile has UWI": uwi_from_las != "",
            "Survey data loaded": isinstance(global_cfg.get("survey_df"), pd.DataFrame),
            "Survey database contains current borehole UWI": len(well_survey_df) > 0,
        }

        if all(check.values()):
            self.input_ = input_
            self.global_cfg = global_cfg
            return True
        else:
            self.logger.info(
                f"KnownException: {type(self).__name__} failed check [{check}]."
            )
            return False

    def run(self) -> lasio.LASFile | None:
        """Calculate the path of the data in 3D space based on survey data."""
        try:
            las = calculate_path(self.input_, self.global_cfg["survey_df"])
            return las
        except Exception as exc:
            self.logger.info(
                "KnownException:",
                exc_info=True,
                extra={
                    "process_": "Skippy",
                    "step_": type(self).__name__,
                    "input_": self.global_cfg["input_"].name,
                },
            )
            return None

    def save_method(self):
        """Save the output."""
        save_las(self.output, self.name, self.global_cfg)
