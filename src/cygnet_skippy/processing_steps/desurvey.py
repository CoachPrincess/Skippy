import lasio

import wellpathpy as wp
import pandas as pd
import geo_digital_tools as gdt
from geo_digital_tools.cygnet import Step

# from cygnet_skippy.processing_steps.common import save


def calculate_path(input_: lasio.LASFile, survey_df: pd.DataFrame):
    # pull data out of the curve
    las_depths = input_.curves["DEPTH"].data
    uwi_from_file = input_.well.UWI.value
    survey_df = survey_df[survey_df["BoreholeId"] == uwi_from_file].sort_values("MD")

    # fit the curve and resample based on depths in the las
    wp_dev = wp.deviation(
        survey_df["MD"], survey_df["Inclination"], survey_df["Azimuth"]
    )
    out = wp_dev.minimum_curvature()
    out = out.to_wellhead(
        surface_northing=survey_df["Latitude"][0],
        surface_easting=survey_df["Longitude"][0],
    )
    out = out.to_tvdss(
        datum_elevation=0
    )  # NOTE is this datum elevation available somwhere?
    resampled = out.resample(las_depths)

    # extract the arrays of the x,y,z coords and add them to the curves section
    input_.append_curve(
        "X_LOC",
        data=resampled.northing,
        unit="M",
        descr="Catesian location depth point in X.",
    )
    input_.append_curve(
        "Y_LOC",
        data=resampled.easting,
        unit="M",
        descr="Catesian location depth point in Y.",
    )
    input_.append_curve(
        "Z_LOC",
        data=resampled.depth,
        unit="M",
        descr="Catesian location depth point in Z.",
    )

    return input_


class DeSurvey(Step):
    """Use minimum Curviture to calcualte the path of the drill hole through the subsurface."""

    def canhandle(self, input_, global_cfg: dict) -> bool:
        """Desurvey requires a LAS file, 'survey_df' config key, and for there to be values in survey_df associated with the lasobject."""
        # TODO confirm behaviour if file UWI empty
        uwi_from_file = input_.well.UWI.value
        check = {
            "Input is valid": isinstance(input_, lasio.LASFile),
            "Config is valid": "survey_df" in global_cfg.keys()
            and isinstance(global_cfg["survey_df"], pd.DataFrame),
            "Survey data exists": len(
                global_cfg["survey_df"][
                    global_cfg["survey_df"]["BoreholeId"] == uwi_from_file
                ]
            )
            > 0,
        }

        if all(check.values()):
            self.input_ = input_
            self.global_cfg = global_cfg
            return True
        else:
            gdt.KnownException(f"{type(self).__name__} failed check [{check}].")
            return False

    def run(self) -> lasio.LASFile | None:
        """Calculate the path of the data in 3D space based on survey data."""
        try:
            return calculate_path(self.input_, self.global_cfg["survey_df"])
        except Exception as exc:
            gdt.KnownException(f"Error in {type(self).__name__}: {exc}")
            return None

    # TODO enable this when the curve-merge is pulled in
    # def save_method(self):
    #     """Save the output."""
    #     try:
    #         save(self.output, self.name, self.global_cfg)
    #     except Exception as exc:
    #         gdt.KnownException(
    #             f"{self.global_cfg['input_'].name} - Failed to Write {str(exc)}"
    #         )
