"""Define the Step to use minimum curviture to calculate well path."""

import logging

import geo_digital_tools as gdt
import lasio
import numpy as np
import pandas as pd
import wellpathpy as wp
from geo_digital_tools.cygnet import Step

from cygnet_skippy.steps.common import save_las

logger = logging.getLogger(__name__)


def calculate_path(input_: lasio.LASFile, survey_df: pd.DataFrame) -> lasio.LASFile:
    # pull data out of the curve
    las_depths = input_.curves["DEPTH"].data
    num_depths = len(las_depths)
    uwi_from_file = input_.well.UWI.value
    survey_df = survey_df[survey_df["BoreholeId"] == uwi_from_file].sort_values("MD")

    # fit the curve and resample based on depths in the las
    wp_dev = wp.deviation(
        survey_df["MD"], survey_df["Inclination"], survey_df["Azimuth"]
    )
    out = wp_dev.minimum_curvature()

    # FIXME think more about what CRS we should use
    lat = input_.well.LAT.value
    long = input_.well.LONG.value

    out = out.to_wellhead(
        surface_northing=lat,
        surface_easting=long,
    )
    out = out.to_tvdss(
        datum_elevation=0
    )  # NOTE is this datum elevation available somwhere?
    resampled = out.resample(
        las_depths,
    )

    x = resampled.northing
    y = resampled.easting
    z = resampled.depth
    # FIXME this is a lazy way to ensure that the arrays are the same lenght
    if len(x) != num_depths:
        x = np.pad(x, (0, num_depths), constant_values=np.nan)
    if len(y) != num_depths:
        y = np.pad(y, (0, num_depths), constant_values=np.nan)
    if len(z) != num_depths:
        z = np.pad(z, (0, num_depths), constant_values=np.nan)

    # extract the arrays of the x,y,z coords and add them to the curves section
    input_.append_curve(
        "X_LOC",
        data=x,
        unit="M",
        descr="Catesian location depth point in X.",
    )
    input_.append_curve(
        "Y_LOC",
        data=y,
        unit="M",
        descr="Catesian location depth point in Y.",
    )
    input_.append_curve(
        "Z_LOC",
        data=z,
        unit="M",
        descr="Catesian location depth point in Z.",
    )

    return input_


class DeSurvey(Step):
    """Use minimum Curviture to calcualte the path of the drill hole through the subsurface."""

    def canhandle(self, input_, global_cfg: dict) -> bool:
        """Desurvey requires a LAS file, 'survey_df' config key, and for there to be values in survey_df associated with the lasobject."""
        # TODO confirm behaviour if file UWI empty
        uwi_from_file = "qwertyuiopasdfghjklzxcvbnm"
        try:
            uwi_from_file = input_.well.UWI.value
            las_check = True
        except AttributeError as e:
            las_check = False
            logger.info(
                f"KnownException: Las file missing Identifier Fields.",
                exc_info=True,
                extra={
                    "process_": "Skippy",
                    "step_": type(self).__name__,
                    "input_": {self.input_},
                },
            )

        survey_df = global_cfg["survey_df"]
        well_survey_df = survey_df[survey_df["BoreholeId"] == uwi_from_file]

        check = {
            "Input is valid": isinstance(input_, lasio.LASFile),
            "Config is valid": "survey_df" in global_cfg.keys()
            and isinstance(global_cfg["survey_df"], pd.DataFrame),
            "Survey data exists": len(well_survey_df) > 0,
            "Las has Ids": las_check,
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
            return calculate_path(self.input_, self.global_cfg["survey_df"])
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
