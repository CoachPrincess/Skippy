"""Curve harmonisation and metadata validation module.

This module provides functionality for harmonising curve data and validating metadata
in LAS files as part of the Skippy petrophysical data processing pipeline.
"""

import logging
from typing import Any

import lasio
from gswa_atratus.cygnet import Step

from gswa_skippy.steps.common import save_las, check_unit_needs_conversion, convert_unit

logger = logging.getLogger(__name__)


class HarmoniseCurves(Step):
    """Harmonise curve metadata and remove redundant curves.

    This processing step standardises curve mnemonics to preferred aliases and
    removes redundant curves based on expert configuration. It ensures consistent
    curve naming across different logging operators and removes lower-ranked
    duplicate curves while preserving the highest quality data.

    The harmonisation process:
    1. Deletes lower-ranked redundant curves
    2. Renames curves to configured preferred mnemonics
    3. Updates curve descriptions with standard text and provenance

    Attributes:
        input_: LAS file object to be harmonised.
        global_cfg: Global configuration containing expert_config with curve aliases.
    """

    def canhandle(self, input_: lasio.LASFile, global_cfg: dict[str, Any]) -> bool:
        """Validate input requirements for curve harmonisation.

        Ensures the input is a valid LAS file and that expert configuration
        contains the required Curve_alias mapping for curve standardization.

        Args:
            input_: LAS file object to validate.
            global_cfg: Global configuration dictionary that must contain
                expert_config with Sections and Curve_alias mappings.

        Returns:
            True if input can be processed, False otherwise.

        Note:
            Logs warning with specific check failures and filename when
            validation fails to assist with troubleshooting.
        """
        check = [True]
        # check globals
        required_global_keys = ["expert_config"]
        required_global_types = [dict]

        for k, t in zip(required_global_keys, required_global_types):
            if k in global_cfg.keys():
                if not isinstance(global_cfg[k], t):
                    self.logger.critical(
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
                self.logger.critical(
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
            self.logger.critical(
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

    def run(self) -> lasio.LASFile | None:
        """Execute curve harmonisation workflow.

        Applies expert configuration standards to standardise curve mnemonics and
        remove redundant curves. The process ensures consistent naming across
        different logging operators and preserves only the highest quality curves.

        Returns:
            Harmonised LAS file with standardised curve mnemonics and descriptions,
            or None if processing fails due to configuration or data issues.

        Note:
            All exceptions are logged with full context including step name,
            input filename, and error details for debugging.
        """
        config = self.global_cfg["expert_config"]
        meta_alias_config = config["Sections"]["Curve_alias"]
        descr_config = config["Descriptions"]
        units_config = config["Units"]

        try:
            las = del_low_rank_curves(self.input_, meta_alias_config)
            las = set_curve_mnemonic(las, meta_alias_config)
            las = set_curve_units(las, units_config)
            las = set_curve_descriptions(las, descr_config)  # Perform last for json
            return las
        except Exception as exc:
            self.logger.warning(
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
        """Save the harmonised LAS file with standardised curve metadata.

        Saves the processed LAS file containing harmonised curve mnemonics and
        descriptions to the configured output directory using the standard save_las
        function.
        """
        save_las(self.output, self.name, self.global_cfg)


def gen_file_name(las: lasio.LASFile) -> str:
    """Generate a filesystem-safe filename from LAS well metadata.

    Creates a descriptive filename using well name, depth range, units, and step
    size. Special characters are replaced with underscores to ensure filesystem
    compatibility across different operating systems.

    Args:
        las: LAS file object containing well header information (WELL, STRT, STOP,
            STEP parameters).

    Returns:
        Formatted filename string following the pattern:
        {well_name}__{start_depth}-{stop_depth}__{unit}__{step}.las

    Example:
        For a well named "Test-Well #1" from 1000-2000m with 0.5m step:
        Returns: "Test_Well__1_1000.0-2000.0__m__0.5.las"
    """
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


def set_curve_mnemonic(las: lasio.LASFile, config: dict[str, Any]) -> lasio.LASFile:
    """Rename curve mnemonics to preferred aliases from expert configuration.

    Standardises curve names by replacing various operator-specific mnemonics with
    configured preferred aliases. The original mnemonic is preserved in a temporary
    attribute for later use in curve descriptions.

    Lasio has special handling of curves with duplicate names. It will append
    ``:1``, ``:2``, etc, to the mnemonic, and store the original mnemonic in
    ``Lasio.CurveItem.original_mnemonic``.

    Args:
        las: LAS file object with curves to be renamed.
        config: Curve alias configuration dictionary mapping preferred mnemonics to
            lists of acceptable aliases.

    Returns:
        Modified LAS file with curves renamed to preferred mnemonics. Original
        mnemonics stored in mnemonic_temp attribute for provenance tracking.

    Note:
        Curves not found in the configuration are marked for deletion and have
        mnemonic_temp set to None.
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
        logger.debug(
            f"KnownException: Curves {delete_mnemonics} are not configured."
            " They will be deleted from the LAS file."
        )
        for m in delete_mnemonics:
            las.delete_curve(m)
    return las


def set_curve_descriptions(las: lasio.LASFile, config: dict[str, Any]) -> lasio.LASFile:
    """Update curve descriptions with standardised text and provenance information.

    Applies configured standard descriptions to curves and appends the original
    source mnemonic for data provenance. This function must be called after
    set_curve_mnemonic() which stores the original mnemonic in mnemonic_temp.

    Args:
        las: LAS file object with curves to update. Must have mnemonic_temp
            attribute set by prior call to set_curve_mnemonic().
        config: Descriptions configuration dictionary mapping curve mnemonics to
            standard description text.

    Returns:
        Modified LAS file with updated curve descriptions including standard text
        and original mnemonic provenance.

    Note:
        Unconfigured curves are logged but not modified, as they should have been
        handled by set_curve_mnemonic().
    """
    for curve in las.curves[:]:
        try:
            curve.descr = (
                config[curve.mnemonic]
                + f' # Source "{curve.mnemonic_temp}, {curve.unit} {curve.value}; {curve.descr}"'
            )
        except KeyError as exc:
            logger.debug(
                f"KnownException: Unconfigured curves [{curve.mnemonic}]"
                " aren't touched by this function.",
                exc_info=True,
            )
    return las


def set_curve_units(las: lasio.LASFile, config: dict[str, Any]) -> lasio.LASFile:
    """Update curve units with standardised text, failing if it needs conversion."""
    for curve in las.curves[:]:
        unit = config.get(curve.mnemonic, "")
        if check_unit_needs_conversion(curve, unit):
            curve, unit = convert_unit(curve, unit)
        curve.unit = unit
    return las


def del_low_rank_curves(las: lasio.LASFile, config: dict[str, Any]) -> lasio.LASFile:
    """Remove redundant curves based on preferential ranking.

    When multiple curves from the same alias group exist in the LAS file, this
    function preserves only the highest-ranked curve according to expert
    configuration. The ranking reflects data quality and reliability preferences.

    Args:
        las: LAS file object potentially containing redundant curves from multiple
            logging runs or different operators.
        config: Curve alias configuration dictionary where each alias group is
            ordered by preference (first = highest quality).

    Returns:
        Modified LAS file with redundant lower-ranked curves removed, preserving
        only the best available curve for each measurement type.

    Note:
        If no curves from an alias group are present, no deletion occurs. The
        function processes each alias group independently.
    """
    for alias_group in config.values():
        # Identify all curves in the LAS file that belong to the same alias group
        curve_group = [c.mnemonic for c in las.curves[:] if c.mnemonic in alias_group]

        # Find the highest-ranked alias present in the file
        # TODO The first match in the alias_group list is assumed as the preferred curve
        # This is not necessarily true. More information could be pulled from the description.
        top_alias = ""
        for alias in alias_group:
            if alias in curve_group:
                top_alias = alias
                break  # Stop at first match - this is the highest ranked

        # Remove all lower-ranked curves from the same alias group
        # Generator expression creates curves to delete (all except top_alias)
        # NOTE: If no match is found (top_alias == ""), nothing is deleted
        delete_curves = (alias for alias in curve_group if alias != top_alias)
        for dc in delete_curves:
            las.delete_curve(dc)

    return las
