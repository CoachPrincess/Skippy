"""Utilities for standardising coordinate-related units in LAS files."""

from __future__ import annotations

import logging
from typing import Any

import gswa_atratus
import lasio
import pandas as pd
import utm
from gswa_atratus.cygnet import Step

from gswa_skippy.steps.common import DevIssue, save_las

logger = logging.getLogger(__name__)


def clean_latlon(las: lasio.LASFile) -> lasio.LASFile:
    """Normalise latitude/longitude precision to six decimal places.

    Args:
        las (lasio.LASFile): LAS file whose well header contains LATI/LONG.

    Returns:
        lasio.LASFile: Input LAS with formatted latitude/longitude values.
    """
    las.well.LATI.value = f"{float(las.well.LATI.value):.6f}"
    las.well.LATI.unit = "deg"
    las.well.LONG.value = f"{float(las.well.LONG.value):.6f}"
    las.well.LONG.unit = "deg"
    return las


def calc_utm(las: lasio.LASFile) -> lasio.LASFile:
    """Add UTM-derived coordinates to the LAS well header.

    Args:
        las (lasio.LASFile): LAS file with populated LATI/LONG values.

    Returns:
        lasio.LASFile: Input LAS with ``XCOORD``, ``YCOORD`` and ``ZONE`` populated.
    """
    # ``utm.from_latlon`` returns projected Easting/Northing plus zone info.
    coord_utm = utm.from_latlon(float(las.well.LATI.value), float(las.well.LONG.value))
    coord_utm = (
        (f"{coord_utm[0]:.2f}"),
        (f"{coord_utm[1]:.2f}"),
        (f"{coord_utm[2]}{coord_utm[3]}"),
    )
    las.well.XCOORD.value = coord_utm[0]
    las.well.XCOORD.unit = "m"
    las.well.XCOORD.descr += " # Calculated by Skippy"
    las.well.YCOORD.value = coord_utm[1]
    las.well.YCOORD.unit = "m"
    las.well.YCOORD.descr += " # Calculated by Skippy"
    las.well["ZONE"] = lasio.HeaderItem(
        mnemonic="ZONE",
        value=coord_utm[2],
        descr="Surface UTM Zone # Calculated by Skippy",
    )
    return las


def _check_depth_unit(
    las: lasio.LASFile,
    config: dict,
    df: pd.DataFrame | None = None,
    check_curves: list[str] = ["DEPTH", "TDD", "TDL"],
    check_params: list[str] = ["STRT", "STOP", "STEP"],
):
    """Return dict containing the unit of config DEPTH + various LAS items + database check.

    Args:
        las: LAS file with populated LATI/LONG values.
        config: Expert Config
        df: Database export (if available)
        check_curves: List of curve mnemonics whose units to gather for checking.
        check_params: List of param mnemonics whose units to gather for checking.
    """
    # Get configured target unit
    config_unit = {"config": config["Units"]["DEPTH"]}

    # Check unit of each available LAS item
    c_units = {m: las.curves[m].unit.lower() for m in check_curves if m in las.curves}
    p_units = {m: las.params[m].unit.lower() for m in check_params if m in las.params}

    # Check WAPIMS depth value (values always m) against LAS depth value (unvalidated unit)
    db_units = {"database": "m"}  # TODO compare values and return "m" if match "m"

    # Merge dictionaries using Union | operator
    units = config_unit | c_units | p_units | db_units
    return units


def convert_depth_unit(las: lasio.LASFile, config: dict, db_df: pd.DataFrame):
    """Convert DEPTH between metric and imperial.

    Conversion of DEPTH is configured by the value in sme_config.Units.DEPTH
    """
    units = _check_depth_unit(las, config, db_df)
    if all(unit == units["config"] for unit in units.values()):
        # All units match target. NOTE: I'm not sure if this is always expected / desired.
        # e.g. Does TDD need to be converted to m, if DEPTH is converted?
        return las
    else:  # Units do not match, convert if possible
        if units["config"] == "m":
            depth_index = las.depth_m  # Use lasio conversion to m
        elif units["config"] == "ft":
            depth_index = las.depth_ft  # use lasio conversion to ft
        else:  # This will happen for TIME index, etc.
            raise DevIssue(
                "LAS Units mismatch config, and conversion is not yet supported."
            ) from NotImplementedError

        las.curves.DEPTH.data = depth_index
        las.curves.DEPTH.unit = units["config"]

        # These are handled in LASFile.write(), but we do them now in case later steps need them.
        las.update_start_stop_step()  # Recalculate from new index
        las.update_units_from_index_curve()  # Update units for strt stop step

        return las


class ConvertUnits(Step):
    """Convert latitude/longitude values to projected UTM coordinates."""

    def canhandle(self, input_: lasio.LASFile, global_cfg: dict[str, Any]) -> bool:
        """Return ``True`` when the LAS file supplies LATI/LONG parameters.

        Args:
            input_ (lasio.LASFile): LAS to validate.
            global_cfg (dict[str, Any]): Global configuration (unused here but
                provided by the framework).

        Returns:
            bool: ``True`` when required parameters exist.
        """
        check = {
            "Input has LATI and LONG params.": (
                "LATI" in input_.well and "LONG" in input_.well
            )
        }
        if any(check.values()):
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
        """Add projected coordinate information to the LAS file.

        Returns:
            lasio.LASFile | None: Updated LAS instance or ``None`` if an error
            occurs (error is logged for visibility).
        """
        try:
            las = calc_utm(self.input_)
            las = clean_latlon(las)
            las = convert_depth_unit(
                las,
                self.global_cfg["expert_config"],
                self.global_cfg["database_df"],
            )
            return las
        except Exception as exc:
            self.logger.critical(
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


# Conversion information from SME

# # Convert caliper data to inches
# merged_df.loc[merged_df['CAL_UNITS'] == 'nan', 'CAL_OUT'] = merged_df['CAL']
# merged_df.loc[merged_df['CAL_UNITS'] == 'CM', 'CAL_OUT'] = merged_df['CAL']/2.54
# merged_df.loc[merged_df['CAL_UNITS'] == 'MM','CAL_OUT'] = merged_df['CAL']/25.4
# merged_df.loc[merged_df['CAL_UNITS'] == 'IN', 'CAL_OUT'] = merged_df['CAL']

# # Convert density data to g/c3
# merged_df.loc[merged_df['DENS_UNITS'] == 'nan', 'DENS_OUT'] = merged_df['DENS']
# merged_df.loc[merged_df['DENS_UNITS'] == 'G/C3', 'DENS_OUT'] = merged_df['DENS']

# # Convert density data to g/c3
# merged_df.loc[merged_df['DCOR_UNITS'] == 'nan', 'DCOR_OUT'] = merged_df['DCOR']
# merged_df.loc[merged_df['DCOR_UNITS'] == 'G/C3', 'DCOR_OUT'] = merged_df['DCOR']

# # Convert compressional data to us/f
# merged_df.loc[merged_df['DTC_UNITS'] == 'nan', 'DTC_OUT'] = merged_df['DTC']
# merged_df.loc[merged_df['DTC_UNITS'] == 'US/F', 'DTC_OUT'] = merged_df['DTC']

# # Convert shear data to us/f
# merged_df.loc[merged_df['DTS_UNITS'] == 'nan', 'DTS_OUT'] = merged_df['DTS']
# merged_df.loc[merged_df['DTS_UNITS'] == 'US/F', 'DTS_OUT'] = merged_df['DTS']

# # Convert gammaray data to gapi
# merged_df.loc[merged_df['GR_UNITS'] == 'nan', 'GR_OUT'] = merged_df['GR']
# merged_df.loc[merged_df['GR_UNITS'] == 'GAPI', 'GR_OUT'] = merged_df['GR']

# # Convert neutron data to V/V
# merged_df.loc[merged_df['NEUT_UNITS'] == 'nan', 'NEUT_OUT'] = merged_df['NEUT']
# merged_df.loc[merged_df['NEUT_UNITS'] == '%', 'NEUT_OUT'] = merged_df['NEUT']/100
# merged_df.loc[merged_df['NEUT_UNITS'] == 'V/V', 'NEUT_OUT'] = merged_df['NEUT']

# # Convert deep resistivity data to ohmm
# merged_df.loc[merged_df['RESD1_UNITS'] == 'nan', 'RESD1_OUT'] = merged_df['RESD1']
# merged_df.loc[merged_df['RESD1_UNITS'] == 'OHMM', 'RESD1_OUT'] = merged_df['RESD1']

# # Convert deep resistivity data to ohmm
# merged_df.loc[merged_df['RESD2_UNITS'] == 'nan', 'RESD2_OUT'] = merged_df['RESD2']
# merged_df.loc[merged_df['RESD2_UNITS'] == 'OHMM', 'RESD2_OUT'] = merged_df['RESD2']

# # Convert gammaray data to gapi
# merged_df.loc[merged_df['RESM_UNITS'] == 'nan', 'RESM_OUT'] = merged_df['RESM']
# merged_df.loc[merged_df['RESM_UNITS'] == 'OHMM', 'RESM_OUT'] = merged_df['RESM']

# # Convert gammaray data to gapi
# merged_df.loc[merged_df['RESS_UNITS'] == 'nan', 'RESS_OUT'] = merged_df['RESS']
# merged_df.loc[merged_df['RESS_UNITS'] == 'OHMM', 'RESS_OUT'] = merged_df['RESS']

# # Convert spontaneous potential data to mV
# merged_df.loc[merged_df['SP_UNITS'] == 'nan', 'SP_OUT'] = merged_df['SP']
# merged_df.loc[merged_df['SP_UNITS'] == 'MV', 'SP_OUT'] = merged_df['SP']

# # Convert photoelectric effect data to B?E
# merged_df.loc[merged_df['PE_UNITS'] == 'nan', 'PE_OUT'] = merged_df['PE']
# merged_df.loc[merged_df['PE_UNITS'] == 'B/E', 'PE_OUT'] = merged_df['PE']

# # Convert potassium data to %
# merged_df.loc[merged_df['POTA_UNITS'] == 'nan', 'POTA_OUT'] = merged_df['POTA']
# merged_df.loc[merged_df['POTA_UNITS'] == 'V/V', 'POTA_OUT'] = merged_df['POTA']*100
# merged_df.loc[merged_df['POTA_UNITS'] == 'PPM', 'POTA_OUT'] = merged_df['POTA']/10000
# merged_df.loc[merged_df['POTA_UNITS'] == '%', 'POTA_OUT'] = merged_df['POTA']

# # Convert thorium data to ppm
# merged_df.loc[merged_df['THOR_UNITS'] == 'nan', 'THOR_OUT'] = merged_df['THOR']
# merged_df.loc[merged_df['THOR_UNITS'] == 'PPM', 'THOR_OUT'] = merged_df['THOR']
# merged_df.loc[merged_df['THOR_UNITS'] == '%', 'THOR_OUT'] = merged_df['THOR']*10000

# # Convert uranium data to ppm
# merged_df.loc[merged_df['URAN_UNITS'] == 'nan', 'URAN_OUT'] = merged_df['URAN']
# merged_df.loc[merged_df['URAN_UNITS'] == 'PPM', 'URAN_OUT'] = merged_df['URAN']
# merged_df.loc[merged_df['URAN_UNITS'] == '%', 'URAN_OUT'] = merged_df['URAN']*10000

# # Convert sonic porosity data to V/V
# #merged_df.loc[merged_df['SPOR_UNITS'] == 'nan', 'SPOR_OUT'] = merged_df['SPOR']
# #merged_df.loc[merged_df['SPOR_UNITS'] == '%', 'SPOR_OUT'] = merged_df['SPOR']/100
# #merged_df.loc[merged_df['SPOR_UNITS'] == 'V/V', 'SPOR_OUT'] = merged_df['SPOR']

# # Convert density porosity data to V/V
# merged_df.loc[merged_df['DPOR_UNITS'] == 'nan', 'DPOR_OUT'] = merged_df['DPOR']
# merged_df.loc[merged_df['DPOR_UNITS'] == '%', 'DPOR_OUT'] = merged_df['DPOR']/100
# merged_df.loc[merged_df['DPOR_UNITS'] == 'V/V', 'DPOR_OUT'] = merged_df['DPOR']


# # these are common units and their conversion factors
# PERC = Unum.unit('%')
# VV = Unum.unit('V/V',PERC*100)
# GCM = Unum.unit('gcm',u.g/u.cm**3)
# PPM = Unum.unit('ppm',PERC*10000)
# FOOT = Unum.unit('foot', u.M*0.3048)
# INCH = Unum.unit('inch', FOOT*12)
# GAPI = Unum.unit('GAPI')
# OHMM = Unum.unit('ohmm',u.ohm)
# UMFT = Unum.unit('usft',u.ms/FOOT)

# uNum_dict = {}
# uNum_dict["m"]      = u.M
# uNum_dict["in"]     = INCH
# uNum_dict["g/cm"]   = GCM
# uNum_dict["us/ft"]  = UMFT
# uNum_dict["gapi"]   = None
# uNum_dict["ppm"]    = PPM
# uNum_dict["ohmm"]   = OHMM
# uNum_dict["deg"]    = None
# uNum_dict['v/v']    = VV
# uNum_dict['mV']     = None
# uNum_dict["B/E"]    = None
# uNum_dict["%"]      = PERC

# def find_source_unit(curve : las.CurveItem) -> Unum.unit:
#     # distance family
#     if curve.mnemonic in ["DEPTH","TVD","TVDSS","YLOC","XLOC","NORTHING","EASTING","CAL","BS"]:
#         pass

#     # percentage family
#     elif curve.mnemonic in ["THOR","URAN","NEUT","SPOR","DPOR","POT"]:
#         pass

#     # cond v resisitivty
#     elif curve.mnemonic in ["RESD","RESM","RESS"]:
#         pass

#     # non-convert family
#     elif curve.mnemonic in ["DENS","DCOR","DTC","DTS","GR","INC","AZI","SP","PE"]:
#         return None

# def find_target_unit(curve_mnemonic : str, config : dict) -> Unum.unit:
#     for k,v in config.items():
#         if curve_mnemonic in v:
#             target_unit = uNum_dict[k]
#             return target_unit
#     return None

# def set_distance_units(array, s_unit, t_unit):
#     source = s_unit * array
#     converted = source.asUnit(t_unit)
#     return converted.asNumber()

# def correct_units(las_obj: las.LASFile, config: dict, save: bool = False):
#     for curve in las_obj.curves():
#         t_unit = find_target_unit(curve.mnemonic, config)
#         s_unit = find_source_unit(curve)

#         if None in [t_unit,s_unit]:
#             KnownException('Unit Convert Failed')
#             pass

#         if None not in  [t_unit,s_unit]:
#             # apply the conversion
#             result = set_distance_units(curve.data,s_unit,t_unit)
#             curve.data = result

#     # optionally save

#     # return the modified las object
#     return None


# def harmonise_coords(
#     input_latlon: tuple[str] | None = None,
#     input_utm: tuple[str, str, str] | None = None,
#     northern=False,
# ) -> tuple[tuple[str]]:
#     """Clean all coordinates and validate existing. Written for S Hemisphere.

#     Calculates UTM from wgs84 and wgs84 from UTM.
#     TODO? If both exist, validate they are within a tolerance
#     Best effort in pre-cleaning values for calculation.

#     Args:
#         input_latlon: lat/lon
#         input_utm: E/N/Zone
#         northern: True if assuming input from Northern Hemisphere

#     Returns:
#         coord_latlon: lat/lon to 6 decimal places.
#         coord_utm: UTM E/N/Zone to 2 decimal places.
#     """
#     if input_latlon is None and input_utm is None:
#         raise ValueError("Must specify at least one of the input coordinate options.")

#     def _dms_to_decimal(dms: str) -> float | None:
#         """Extract 3 int or decimal numbers with arbitrary character seps."""
#         reg = re.compile(r"(\d+(?:\.\d+)?).*?(\d+(?:\.\d+)?).*?(\d+(?:\.\d+)?)")
#         match = reg.search(dms)
#         try:
#             d, m, s = match.groups()
#         except ValueError:
#             logger.info("KnownError: Invalid dms coords found for %s.", dms)
#             return None
#         return float(d) + float(m) / 60 + float(s) / (60 * 60)

#     if input_latlon is not None:
#         try:  # TODO better check for Decimal degrees vs DMS.
#             lat, lon = input_latlon
#             lat = float(lat)
#             lon = float(lon)
#         except ValueError:
#             lat = _dms_to_decimal(input_latlon[0])
#             lon = _dms_to_decimal(input_latlon[1])
#             if not northern:
#                 lat *= -1  # Make Southern Hemisphere

#         coord_utm = utm.from_latlon(lat, lon)
#         coord_utm = (
#             (f"{coord_utm[0]:.2f}"),
#             (f"{coord_utm[1]:.2f}"),
#             (f"{coord_utm[2]} {coord_utm[3]}"),
#         )

#     if input_utm is not None:
#         reg = re.compile(r"(\d+\.\d+|\d+)")
#         e, n, z = input_utm
#         e = float(reg.findall(e)[0])
#         n = float(reg.findall(n)[0])
#         z = float(reg.findall(z)[0])
#         coord_latlon = utm.to_latlon(e, n, z, None, northern=northern)
#         coord_latlon = (f"{coord_latlon[0]:.6f}", f"{coord_latlon[1]:.6f}")

#     # TODO compare input and calculated coords to check UTM and latlon are close

#     output_latlon = coord_latlon or input_latlon  # Prefer harmonise values
#     output_utm = coord_utm or input_utm  # Fallback on input values "as-is"

#     return (output_latlon, output_utm)
