"""Demonstration script for desurvey calculations using wellpathpy.

This script demonstrates how to perform deviation survey calculations
on well logging data using the wellpathpy library.
"""
from cygnet_skippy.steps.las_formatting import safe_read_las

import pandas as pd
import numpy as np
import wellpathpy as wp


if __name__ == "__main__":
    # spec a file
    las_result = safe_read_las(
        r"C:\workplace\bid_compliant\GDI_C001_skippy\Data\8\hussar_1.las"
    )
    uwi_from_file = las_result.well.UWI.value

    # these will be API Calls

    meta_data_uwi = meta_data[meta_data["UWI"] == uwi_from_file]
    result = survey[survey["BoreholeId"] == uwi_from_file].sort_values("MD")

    print(f"Deteceted UWI : {uwi_from_file}", end="\n")
    print(las_result.curves.keys(), end="\n")
    print(meta_data_uwi, end="\n")
    print(result)

    var_to_vis = "GR"

    # pull data out of the curve
    las_depths = las_result.curves["DEPT"].data
    visual_col = las_result.curves[var_to_vis].data

    # fit the curve and resample based on depths in the las
    wp_dev = wp.deviation(result["MD"], result["Inclination"], result["Azimuth"])
    out = wp_dev.minimum_curvature()
    out = out.to_wellhead(surface_northing=1, surface_easting=1)
    out = out.to_tvdss(datum_elevation=0)

    resampled = out.resample(las_depths)

    # the arrays of the x,y,z coords
    x_1 = resampled.northing
    y_1 = resampled.easting
    z_1 = resampled.depth

    # filter visual col to same extent
    las_valid_depths = np.logical_and(
        las_depths >= min(result["MD"]), las_depths <= max(result["MD"])
    )
    scalars = visual_col[las_valid_depths]

    # visualise in 3D
    import pyvista as pv

    points = np.column_stack((x_1, y_1, z_1 * -1))
    poly = pv.lines_from_points(points)
    poly["scalars"] = scalars
    tube = poly.tube(radius=10)
    plotter = pv.Plotter(
        notebook=False, title=f"Plotting {uwi_from_file} - {var_to_vis}"
    )
    plotter.add_mesh(tube, cmap="spectral", clim=[0, 250])
    plotter.show()
