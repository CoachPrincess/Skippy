from pathlib import Path
import lasio

import geo_digital_tools as gdt
from geo_digital_tools.cygnet import Step


class MetaDataCorrection(Step):
    def canhandle(self, input_: lasio.LASFile, global_cfg: dict) -> bool:
        """This determines if the provided input is for meta-data correction is valid.

        Presently the input arguement is expanded into 3 variables.
        """
        check = [True]
        # check globals
        required_global_keys = ["expert_config"]
        required_global_types = [dict]

        for k, t in zip(required_global_keys, required_global_types):
            if k in global_cfg.keys():
                if not isinstance(global_cfg[k], t):
                    gdt.KnownException(f"Global : {k} was wrong type {t}.")
                    check.append(False)
            else:
                gdt.KnownException(f"Global : {k} missing.")
                check.append(False)

        if not isinstance(input_, lasio.LASFile):
            check.append(False)
            gdt.KnownException(f"Input : {input_} was wrong type {t}.")

        if all(check):
            self.input_ = input_
            self.global_cfg = global_cfg
            return True
        else:
            return False

    def run(self):
        """Corrects meta data to facilitate later reprocessing."""
        config = self.global_cfg["expert_config"]
        meta_alias_config = config["meta_alias"]
        descr_config = config["descriptions"]

        las1 = del_low_rank_curves(self.input_, meta_alias_config)
        las2 = set_curve_mnemonic(las1, meta_alias_config)
        las3 = set_curve_descriptions(las2, descr_config)

        return las3

    def save_method(self):
        """Save the output."""
        try:
            save_location = (
                Path(self.global_cfg["expert_config"]["save_location"]) / self.name
            )
            save_location.mkdir(parents=True, exist_ok=True)
            new_name = save_location / self.global_cfg["input_"].name
            self.output.write(str(new_name), version=2.0)
        except Exception as exc:
            gdt.KnownException(
                f"{self.global_cfg['input_'].name} - Failed to Write {str(exc)}"
            )


def gen_file_name(las: lasio.LASFile):
    """Calculate a valid filename from the Well name of the las file."""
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


def set_curve_mnemonic(las: lasio.LASFile, config: dict) -> lasio.LASFile:
    """Overwrite the mnemonic in las file with a preferred alias.

    The source mnemonic is preserved in the description, using set_curve_description().
    """
    for curve in las.curves[:]:
        for preferred_alias, alias_group in config.items():
            if curve.mnemonic in alias_group:
                original_mneonic = curve.mnemonic
                curve.mnemonic = preferred_alias
                curve.mnemonic_temp = original_mneonic
                break  # Stop processing current curve mnemonic
        else:
            gdt.KnownException(
                f"[{curve.mnemonic}] does not appear in config."
                " In a future release, it will be deleted."
            )
            # TODO las.delete_curve(curve.mnemonic)
            curve.mnemonic_temp = None
    return las


def set_curve_descriptions(las: lasio.LASFile, config: dict) -> lasio.LASFile:
    """Set the description for each curve in las to note the source file mnemonic.

    This funciton assumes that set_curve_mnemonic() has been run first.
    curve_mnemonic() checks that the curve mnemonic has been configured.
    """
    for curve in las.curves[:]:
        try:
            curve.descr = (
                config[curve.mnemonic]
                + f" - Source File Mnemonic [{curve.mnemonic_temp}]"
            )
        except KeyError as exc:
            gdt.KnownException(
                f"Unconfigured curves [{curve.mnemonic}]"
                " aren't touched by this function."
            )
    return las


def del_low_rank_curves(las: lasio.LASFile, config: dict) -> lasio.LASFile:
    """Delete lower ranked redundant curves, based on expert config.

    The expert config contains a preferential ranking of curves.
    This function iteratively searches a las file for the presence of a group of curves,
    and deletes all but the top ranked curve.
    """
    for alias_group in config.values():
        # All curves in file, that are in the same configured group of aliases
        curve_group = (c.mnemonic for c in las.curves[:] if c.mnemonic in alias_group)

        # Select the top ranked alias from config
        top_alias = ""
        for alias in alias_group:
            if alias in curve_group:
                top_alias = alias
                break

        # Delete all other curves from the file that are in that alias group
        # NOTE if no match is found then nothing is deleted
        delete_curves = (alias for alias in curve_group if alias != top_alias)
        for dc in delete_curves:
            las.delete_curve(dc)

    return las
