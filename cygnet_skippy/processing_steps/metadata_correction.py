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
    for curve_i in las.curves[:]:
        for alias, alias_list in config.items():
            if curve_i.mnemonic in alias_list:
                o_mneonic = curve_i.mnemonic
                curve_i.mnemonic = alias
                curve_i.mnemonic_temp = o_mneonic

            else:
                # log an warning
                # Columns not defined in config to be dropped
                # FIXME what should this warning say?
                pass
    return las


def set_curve_descriptions(las, config):
    for curve_i in las.curves[:]:
        if curve_i.mnemonic in list(config.keys()):
            curve_i.descr = config[curve_i.mnemonic] + f' - Source File Mnemonic [{curve_i.mnemonic_temp}]'
        else:
            # log an warning
            # Columns not defined in config to be dropped
            # FIXME what should this warning say?
            pass

    return las

def del_low_rank_curves(las, config):
    
    for child_mnemon in config.values():

        # select the all curves in a family
        curve_family = [c.mnemonic for c in las.curves[:] if c.mnemonic in child_mnemon]

        # find the first one to appear in the configured list
        selection = ''
        for c in child_mnemon:
            if c in curve_family:
                selection = c
                break

        # isolate the other family members and delete them
        # NOTE if no match is found then nothing is deleted
        delete_curves = [cm for cm in curve_family if cm != selection]
        for dc in delete_curves:
            las.delete_curve(dc)
        
    return las

def correct_meta_data(las_obj: LASFile, config: dict, save: bool = False):
    """Corrects meta data to facilitate later reprocessing.

    Keyword arguments:
    las_obj -- a las file object
    config -- a dict of the column names and aliases
    output_file_path -- a bool if to save the output of this step, defaults to not
    """
    meta_alias_config = config["meta_alias"]
    descr_config = config["descriptions"]

    las1 = del_low_rank_curves(las_obj, meta_alias_config)
    las2 = set_curve_mnemonic(las1, meta_alias_config)
    las3 = set_curve_descriptions(las2, descr_config)

    if save:
        output_file_path = Path(config["save_path"]) / gen_file_name(
            las_obj
        )  # should make the folder if not exists
        las3.write(str(output_file_path), version = 2.0)
        return las3
    if not save:
        return las3
