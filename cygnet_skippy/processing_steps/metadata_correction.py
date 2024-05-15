from pathlib import Path
from lasio import LASFile


def gen_file_name(las):
    # FIXME when these fields are empty what do we do?
    well_name = str(las.well.WELL.value).strip()
    valid_well = "".join(
        c if c.isalnum() or c in ["-", "_"] else "_" for c in well_name
    )
    start_depth = round(las.well.STRT.value, 2)
    stop_depth = round(las.well.STOP.value, 2)
    start_unit = las.well.STRT.unit
    step = las.well.STEP.value
    file_name = f"{valid_well}__{start_depth}-{stop_depth}__{start_unit}__{step}.las"
    return file_name


def set_curve_mnemonic(las, config):
    o_mneonic_dict = {}
    for curve_i in las.curves[:]:
        for alias, alias_list in config.items():
            if curve_i.mnemonic in alias_list:
                o_mneonic_dict[alias] = curve_i.mnemonic
                o_mneonic = curve_i.mnemonic
                curve_i.mnemonic = alias
                curve_i.original_mnemonic = o_mneonic 
            else:
                # log an warning
                # Columns not defined in config to be dropped
                # FIXME what should this warning say?
                pass
    return las


def set_curve_units(las, config):
    for curve_i in las.curves[:]:
        if curve_i.mnemonic.lower() in [x.lower() for x in config.keys()]:
            curve_i.unit = config[curve_i.mnemonic]
        else:
            # log an warning
            # FIXME what should this warning say?
            # there should be no cases curves that don't have defined units
            pass
    return las


def set_curve_descriptions(las, config, o_mnemonic_dict):
    for curve_i in las.curves[:]:
        if curve_i.mnemonic.lower() in [x.lower() for x in config.keys()]:
            curve_i.descr = config[curve_i.mnemonic] + f' - Source File Mnemoic [{o_mnemonic_dict[curve_i.mnemonic]}]'
        else:
            las.delete_curve(curve_i.mnemonic)
            # log an warning
            # FIXME what should this warning say?
            # there should be no cases curves that don't have defined description
            pass
    return las

def correct_meta_data(las_obj: LASFile, config: dict, save: bool = False):
    """Corrects meta data to facilitate later reprocessing.

    Keyword arguments:
    las_obj -- a las file object
    config -- a dict of the column names and aliases
    output_file_path -- a bool if to save the output of this step, defaults to not
    """
    meta_alias_config = config["meta_alias"]
    units_config = config["units"]
    descr_config = config["descriptions"]

    las1, o_mnemonic_dict = set_curve_mnemonic(las_obj, meta_alias_config)
    las2 = set_curve_units(las1, units_config)
    las3 = set_curve_descriptions(las2, descr_config, o_mnemonic_dict)

    if save:
        output_file_path = Path(config["save_path"]) / gen_file_name(
            las_obj
        )  # should make the folder if not exists
        las3.write(str(output_file_path), version=2.0)
        return las3
    if not save:
        return las3
