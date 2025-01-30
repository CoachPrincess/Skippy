from pathlib import Path
from lasio import LASFile

import geo_digital_tools as gdt
from geo_digital_tools.cygnet import Step


class MetaDataCorrection(Step):

    def canhandle(self, input: Path, globals: dict) -> bool:
        """
        This determines if the provided input is for meta-data correction is valid.

        Presently the input arguement is expanded into 3 variables.
        """
        check = [True]
        # check globals
        required_global_keys = ["expert_config"]
        required_global_types = [dict]

        for k, t in zip(required_global_keys, required_global_types):
            if k in globals.keys():
                if not isinstance(globals[k], t):
                    gdt.KnownException(f"Global : {k} was wrong type {t}.")
                    check.append(False)
            else:
                gdt.KnownException(f"Global : {k} missing.")
                check.append(False)

        if not isinstance(input, LASFile):
            check.append(False)
            gdt.KnownException(f"Input : {input} was wrong type {t}.")

        if all(check):
            self.input = input
            self.globals = globals
            return True
        else:
            return False

    def run(self):
        """Corrects meta data to facilitate later reprocessing.

        Keyword arguments:
        las_obj -- a las file object
        config -- a dict of the column names and aliases
        save -- a bool if to save the output of this step, defaults to not
        """
        config = self.globals["expert_config"]

        meta_alias_config = config["meta_alias"]
        descr_config = config["descriptions"]

        las1 = del_low_rank_curves(self.input, meta_alias_config)
        las2 = set_curve_mnemonic(las1, meta_alias_config)
        las3 = set_curve_descriptions(las2, descr_config)

        return las3

    def save_method(self):
        """Save the output."""
        try:
            save_location = self.globals["expert_config"]["save_location"] / Path(
                self.name
            )
            save_location.mkdir(parents=True, exist_ok=True)
            new_name = save_location / self.globals["input"].name
            self.output.write(str(new_name), version=2.0)
        except Exception as e:
            gdt.KnownException(f"{self.input.name} - Failed to Write {str(e)}")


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
                curve_i.mnemonic_temp = None
                pass
    return las


def set_curve_descriptions(las, config):
    for curve_i in las.curves[:]:
        if curve_i.mnemonic in list(config.keys()):
            curve_i.descr = (
                config[curve_i.mnemonic]
                + f" - Source File Mnemonic [{curve_i.mnemonic_temp}]"
            )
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
        selection = ""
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
