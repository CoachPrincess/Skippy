# import unum.units as u
# from unum import Unum
# import lasio as las
# from cygnet_skippy.utils.exceptions import KnownException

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
#     elif curve.menmonic in ["RESD","RESM","RESS"]:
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
