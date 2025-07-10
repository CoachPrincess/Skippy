import logging

import lasio
from geo_digital_tools.cygnet import Step

from cygnet_skippy.steps.common import save_las

logger = logging.getLogger(__name__)


class HarmoniseCurves(Step):
    """Delete redundant curves and rename curves to configured preferred name."""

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
                    self.logger.info(
                        f"KnownException: Global : {k} was wrong type {t}.",
                        exc_info=True,
                        extra={
                            "process_": "Skippy",
                            "step_": type(self).__name__,
                            "input_": global_cfg["input_"].name,
                        },
                    )
                    check.append(False)
            else:
                self.logger.info(
                    f"KnownException: Global : {k} missing.",
                    exc_info=True,
                    extra={
                        "process_": "Skippy",
                        "step_": type(self).__name__,
                        "input_": global_cfg["input_"].name,
                    },
                )
                check.append(False)

        if not isinstance(input_, lasio.LASFile):
            check.append(False)
            self.logger.info(
                f"KnownException: Input was wrong type {t}.",
                exc_info=True,
                extra={
                    "process_": "Skippy",
                    "step_": type(self).__name__,
                    "input_": global_cfg["input_"].name,
                },
            )

        if all(check):
            self.input_ = input_
            self.global_cfg = global_cfg
            return True
        else:
            return False

    def run(self) -> lasio.LASFile:
        """Corrects meta data to facilitate later reprocessing."""
        config = self.global_cfg["expert_config"]
        meta_alias_config = config["Sections"]["Curve_alias"]
        descr_config = config["Descriptions"]

        try:
            las = del_low_rank_curves(self.input_, meta_alias_config)
            las = set_curve_mnemonic(las, meta_alias_config)
            las = set_curve_descriptions(las, descr_config)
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

    def save_method(self) -> None:
        """Save the output."""
        save_las(self.output, self.name, self.global_cfg)


def gen_file_name(las: lasio.LASFile) -> str:
    """Calculate a valid filename from the Well name of the las file."""
    well_name = str(las.well.WELL.value or "UNKNOWN_WELL").strip()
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
    delete_mnemonics: list[str] = []
    for curve in las.curves[:]:
        for preferred_alias, alias_group in config.items():
            if curve.mnemonic in alias_group:
                original_mnemonic = curve.mnemonic
                curve.mnemonic = preferred_alias
                curve.mnemonic_temp = original_mnemonic
                break  # Stop processing current curve mnemonic
        else:
            delete_mnemonics.append(curve.mnemonic)
            curve.mnemonic_temp = None
    if delete_mnemonics:
        logger.warning(
            f"Curves {delete_mnemonics} do not appear in config."
            " In a future release, they will be deleted from the LAS file."
        )
        # TODO las.delete_curve(curve.mnemonic)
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
                + f" # Source File Mnemonic [{curve.mnemonic_temp}]"
            )
        except KeyError as exc:
            logger.debug(
                f"KnownException: Unconfigured curves [{curve.mnemonic}]"
                " aren't touched by this function.",
                exc_info=True,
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
        curve_group = [c.mnemonic for c in las.curves[:] if c.mnemonic in alias_group]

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
