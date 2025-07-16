"""Functions to convert units and coordinate systems."""

import logging
import re

import lasio
import utm
from geo_digital_tools.cygnet import Step

logger = logging.getLogger(__name__)


def check_latlon(las: lasio.LASFile):
    """Ensure LATI and LONG are written with 6 decimal places."""
    las.well.LATI = f"{float(las.well.LATI.value):.6f}"
    las.well.LONG = f"{float(las.well.LONG.value):.6f}"
    return las


def calc_utm(las: lasio.LASFile):
    """Add XCOORD, YCOORD, ZONE to las file."""
    coord_utm = utm.from_latlon(float(las.well.LATI.value), float(las.well.LONG.value))
    coord_utm = (
        (f"{coord_utm[0]:.2f}"),
        (f"{coord_utm[1]:.2f}"),
        (f"{coord_utm[2]} {coord_utm[3]}"),
    )
    las.well.XCOORD = coord_utm[0]
    las.well.XCOORD.descr += " # Calculated by Skippy"
    las.well.YCOORD = coord_utm[1]
    las.well.YCOORD.descr += " # Calculated by Skippy"
    las.other += f"\n# Skippy Calculated UTM Zone {coord_utm[2]}"
    return las


def id_lookup(las: lasio.LASFile, luts: dict | None = None):
    """Replace ID with value from local reference tables for database IDs.

    While these values could be joined from their corresponding tables on
    the online database, a local copy is easier to manage.

    Args:
        las: Las File
        luts: Dictionary containing Well and Parameter sections, with a Look-up
            table for the ID and desired replacement value for each mnemonic expected
            in that section.

    TODO: add lut section to configs and input from global cfg.
    """
    luts = {
        # "Well": {
        #     "PermanentDatumId": {  # PermanentDatumId / WellPermanentDatumType
        #         "1": "AHD",
        #         "2": "ASL",
        #         "3": "ISLW",
        #         "4": "LAT",
        #         "5": "MSL",
        #     }  # This lut is not used in Skippy, but serves as a reference for adding more.
        # },
        "Parameter": {
            "DATUM": {  # WellDepthReferenceType / DepthReferenceId
                "1": "EDF",
                "2": "EKB",
                "3": "ERT",
            }  # In WAPIMS, these are DF, KB, RT
        },
    }

    for section in luts:
        for mnemonic, lut in luts[section].items():
            id_value = str(int(float(las.sections[section].get(mnemonic).value)))
            id_name = lut.get(id_value)
            if id_name is not None:
                # Ensure possibly existing valid values aren't dropped if not found in LUT
                las.sections[section].get(mnemonic).value = id_name
            elif id_value != "":
                Exception(
                    f"A value ({id_value}) exists for {mnemonic} that is not"
                    " referred to by the corresponding Lookup Table."
                )

    return las


class ConvertUnits(Step):
    """Convert units and calculate Northings and Eastings.

    This is designed to run after Parameter and Curve harmonisation, in order to
    simplify the header selection logic.
    """

    def canhandle(self, input_: lasio.LASFile, global_cfg: dict) -> bool:
        """Check input has LATI and LONG coord parameters."""
        check = {
            "Input has LATI and LONG params.": (
                "LATI" in input_.params and "LONG" in input_.params
            )
        }
        if all(check):
            self.input_ = input_
            self.global_cfg = global_cfg
            return True
        else:
            self.logger.warning(
                "%s did not pass input checks [%s] for file %s",
                type(self).__name__,
                check,
                global_cfg["input_"].name,
            )
            return False

    def run(self):
        """Calculate XCOORD and YCOORD parameters from LATI and LONG."""
        try:
            las = check_latlon(self.input_)
            las = calc_utm(las)
            las = id_lookup(las)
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
