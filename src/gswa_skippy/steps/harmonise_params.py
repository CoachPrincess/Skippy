"""Harmonise the parameter section of a LAS file."""

from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from typing import Any

import lasio
import pandas as pd
from fuzzywuzzy import fuzz
import gswa_atratus
from gswa_atratus.cygnet import Step

from gswa_skippy.steps.common import save_las

logger = logging.getLogger(__name__)


class SmeIssue(gswa_atratus.KnownException):
    pass


class DevIssue(gswa_atratus.KnownException):
    pass


class MnemonicIssue(SmeIssue):
    pass


temp_ = "temp_"

# def configure_params(las: lasio.LASFile, cfg: dict) -> lasio.LASFile:
#     """Drop unconfigured parameters and rename remaining to their preferred alias.

#     This uses the param_alias config in the expert config.
#     """
#     in_param_count = len(las.params)

#     las_params = set(las.params.keys())
#     cfg_params = set(itertools.chain.from_iterable(cfg.values()))
#     preferred_aliases = set(cfg.keys())

#     configured_params = {p for p in las_params if p in cfg_params}
#     unconfigured_params = {p for p in las_params if p not in configured_params}

#     drop_param_count = len(unconfigured_params)
#     logger.debug(
#         f"Will delete {drop_param_count} unconfigured parameters [{unconfigured_params}]."
#     )
#     for param in unconfigured_params:
#         las.params.__delitem__(param)

#     # Check for redundant params - keep and rename only the top ranked
#     # These are the configured params that have non-preferred names
#     alias_lookup = invert_dict(cfg)
#     rename_params = (p for p in configured_params if p not in preferred_aliases)
#     rename_todo = {p: alias_lookup[p] for p in rename_params}

#     while rename_todo:
#         param, pref_alias = rename_todo.popitem()
#         if pref_alias in rename_todo.values():
#             # There is more than one param to consider for the preferred alias.
#             for alias in cfg[pref_alias][1:]:
#                 # Check through the alias group. Ordered, the first match is the best.
#                 if alias == param:
#                     # Our todo param is the best available alias
#                     las.params[alias].descr = f"(Was {param}: {las.params[alias].descr})"  # fmt: skip
#                     las.params[alias].mnemonic = pref_alias
#                     break
#                 elif alias in rename_todo:
#                     # Our todo param is a redundant alias
#                     las.params.__delitem__(param)
#                     drop_param_count += 1
#                     break
#         else:  # Only one parameter to choose for best alias
#             las.params[param].descr = f"(Was {param}: {las.params[param].descr})"
#             las.params[param].mnemonic = pref_alias

#     if any(p for p in las.params.keys() if p not in cfg_params):
#         logger.error("Unconfigured or un-renamed params still exist in las file.")

#     if len(las.params) != in_param_count - drop_param_count:
#         gdt.CodeError("Count of Input vs output LAS parameters does not make sense.")
#         logger.error("Parameters went unaccounted.", exc_info=True)

#     return las


# def invert_dict(cfg: dict) -> dict:
#     """Create a {v0:k0,...,v4:k1} dictionary for dict like {k0: [v0,v1,v2], k1: [v3,v4]}.

#     k and v must be strings. Does not support duplicated values.
#     """
#     inverted_dict = {}
#     for key, list_ in cfg.items():
#         for item in list_:
#             if item in inverted_dict:
#                 Exception(f"Duplicate value for {item} in dict.")
#                 logger.critical("Expert config contains duplicate aliases.")
#             inverted_dict[item] = key
#             # inverted_dict[item] = {key: list_.index(item)}
#     return inverted_dict


# def apply_descriptions(las: lasio.LASFile, cfg: dict) -> lasio.LASFile:
#     """Apply preferred descriptions to params that have been standardised already.

#     Assumes that las has passed through configure_params().
#     """
#     for param in las.params:
#         try:
#             param.descr = f"{cfg[param.mnemonic]} " + param.descr
#         except KeyError:
#             logger.debug(f"param [{param.mnemonic}] has no configured description.")
#     return las


def prepare_headers(
    las: lasio.LASFile,
    cfg: dict[str, Any],
) -> lasio.LASFile:
    """Set up configured LAS file headers with standardised units and descriptions.

    Creates temporary headers with prefix ``temp_`` to ensure correct ordering during
    the harmonisation process. This function handles the Version, Well, and Parameter
    sections according to expert configuration standards.

    Processing steps:

    1. Configured items existing in LAS are preserved and standardised
    2. Configured items missing from LAS will be populated in later steps
    3. Unconfigured items are marked for deletion after value extraction

    Args:
        las: LAS file object at early processing stage, containing original headers.
        cfg: Expert configuration dictionary containing Sections, Units, and
            Descriptions mappings for standardization.

    Returns:
        Modified LAS file with temporary headers prepared for value population.

    Note:
        LAS files written and re-read will convert ``temp_`` to ``TEMP_`` due to
        case normalization.
        The DLM (delimiter) parameter receives special handling to maintain
        compatibility with lasio library conventions.
    """
    # Process each configured section (skip curves - handled separately)
    for section, mnemonics in cfg["Sections"].items():
        if section == "Curve_alias":
            continue  # Curves are handled in a separate step.
        for mnemonic in mnemonics:
            # Preserve existing value from original header if present
            prior_value = las.sections[section].get(mnemonic, "").value
            prior_unit = las.sections[section].get(mnemonic).unit

            # Create temporary header with standardised configuration
            temp_section = las.sections[section].get(f"{temp_}{mnemonic}", add=True)
            temp_section.value = prior_value
            # temp_section.unit = cfg["Units"].get(mnemonic, "") # Now handled in Convert units
            temp_section.unit = prior_unit

            # Store metadata as JSON for processing in later steps
            temp_section.descr = json.dumps(
                dict(
                    old_unit=prior_unit,
                    new_unit=cfg["Units"].get(mnemonic, ""),
                    old_descr=las.sections[section].get(mnemonic).descr,
                    new_descr=cfg["Descriptions"].get(mnemonic, "Not used"),
                )
            )

    # DLM is handled by lasio in a generally useful way, but can break things here.
    try:
        las.version[f"temp_DLM"].value = "SPACE"
        las.version[f"temp_DLM"].mnemonic = "DLM"
    except KeyError:  # DLM wasn't present in input las. Lasio will include it.
        pass

    return las


def populate_critical_mnemonics(
    las: lasio.LASFile,
    las_filename: Path,
    critical_mnemonics: list[str] = ["WELL"],
    temp_: str = temp_,
) -> lasio.LASFile:
    """Try really hard to find Mnemonics that are critical to later functionality.

    For example, finding WELL name in any of the sections, or the filename.
    This substep must come before the fuzzymatch_db substep, which depends on
    a value for WELL.

    Args:
        las: LAS file object at early processing stage, containing original headers.
        las_filename: Filename of the open LAS file.
        critical_mnemonics: List of mnemonics that must have values.
        temp_: Overwrite the global temp_ string, that will be added to the mnemonics
            specified. This is used during tests.

    Returns:
        Modified LAS file with required mnemonics populated if possible.

    Raises:
        Mnemonic_Issue: If a required mnemonic cannot be determined.
    """

    def _search(mnemonic: str):
        """Returns the section a mnemonic is in, if it is present in the LAS."""
        for section in las.sections:
            if mnemonic.upper() in section.upper():
                return section

    for mnemonic in critical_mnemonics:
        temp_mnemonic = temp_ + mnemonic
        if not las.params.get(temp_mnemonic).value:
            section = _search(temp_mnemonic)
            if mnemonic in ["WELL"]:  # Assume the filename contains the WELL value.
                las.well[temp_mnemonic].value = las_filename.stem
            elif not section:  # In all other instances, we can't do anything
                raise MnemonicIssue(
                    f"A value for [{mnemonic}] could not be found, and it was marked as required."
                )

    return las


def populate_values(
    las: lasio.LASFile,
    cfg: dict[str, Any],
    db_match: pd.Series | None = None,
) -> lasio.LASFile:
    """Populate temporary headers with values from multiple sources.

    Searches for appropriate values to fill temporary headers created by prepare_headers().
    Values are sourced in priority order: database match, existing LAS values, then
    aliased parameters. Special mnemonics receive custom handling.

    Source priority:

    1. Fuzzy-matched database values (if db_match provided)
    2. Pre-existing values from original LAS headers
    3. Values from aliased parameters within the LAS file

    Args:
        las: LAS file with temporary headers prepared by prepare_headers().
        cfg: Expert configuration containing parameter aliases and standards.
        db_match: Database series matching this well (from fuzzy matching), or None.
            Must contain mnemonics as column names for value lookup.

    Returns:
        LAS file with populated headers and removed temporary prefixes.

    Note:
        - Iterates in reverse order to process ``temp_`` items first
        - LAS files may have Well items in Parameters section and vice versa
        - Items with value "NOTFOUND" are deleted except for elevation references
        - UPPERCASE ``temp_`` prefixes indicate unexpected file write/read cycle
    """
    special_mnemonics = [  # Mnemonics that shouldn't be handled here
        # These will be blank.
        "API",
        "CNTY",
        "CTRY",  # , or say "Australia"
        # Populated by convert_units
        "XCOORD",
        "YCOORD",
        # Misconfigured
        "RMFB",  # Currently AFB is the preferred alias.
    ]

    sections = ["Version", "Well", "Parameter"]
    for section in sections:
        for h in las.sections[section][::-1]:  # Reverse populates the temp_ items first
            if temp_ in h.mnemonic:
                old_mnemonic = h.mnemonic[len(temp_) :]
                old_value = h.value
                d = json.loads(h.descr)
                old_descr = d["old_descr"]
                new_mnemonic = None
                new_value = None

                if old_mnemonic in special_mnemonics:
                    h.mnemonic = old_mnemonic
                    h.descr = d["new_descr"]  # + f' # Special treatment: {h.descr}"'
                    continue  # These will be handled in other steps

                # Priority 1: Try fuzzy-matched database value
                if db_match is not None and old_mnemonic in db_match:
                    # NOTE: If database lookup returns None, will try subsequent options
                    new_mnemonic, new_value, old_descr = _populate_value_from_fuzzydb(
                        old_mnemonic, db_match
                    )

                # Priority 2: Use pre-existing value from original LAS header
                if new_value is None and old_value != "":
                    new_mnemonic = old_mnemonic
                    new_value = old_value
                    old_descr = d["old_descr"]

                # Priority 3: Search for value in aliased parameters within LAS
                if new_value is None:
                    new_mnemonic, new_value, old_descr = _populate_value_from_alias(
                        old_mnemonic, las, cfg["Param_alias"]
                    )

                h.mnemonic = old_mnemonic  # Rename temp to original
                h.descr = (
                    d["new_descr"]
                    + f' # Source "{new_mnemonic} , {d["old_unit"]} {h.value}; {old_descr}"'
                )
                h.value = new_value

                if h.value in ["NOTFOUND"]:
                    if h.mnemonic in ["EKB", "ERT", "EDF"]:
                        pass  # These are deleted after populate_datums()
                    else:
                        logger.debug(
                            f"KnownException: Could not determine value for {old_mnemonic}"
                            f" because: {old_descr} It will be deleted."
                        )
                        del las.sections[section][h.mnemonic]

            else:  # Remove the original mnemonics - this will ensure correct ordering in las file
                del las.sections[section][h.mnemonic]

    return las


def _populate_value_from_alias(
    mnemonic: str,
    las: lasio.LASFile,
    cfg: dict,
) -> tuple[str, str, str]:
    """Find parameter value using alias lookup table from expert configuration.

    Searches for parameter values by checking configured aliases in priority order.
    The first available alias match is selected, allowing preference for higher-quality
    parameter sources while maintaining fallback options.

    The alias lookup table (Param_alias section) is ordered by preference, with
    earlier entries being more desirable sources for parameter values.

    Args:
        mnemonic: Target mnemonic to populate from prepared headers.
        las: LAS file containing potential alias parameters in Well or Parameter sections.
        cfg: Expert configuration containing Param_alias lookup mappings.

    Returns:
        Tuple containing:
        - Source alias name (empty string if not found)
        - Parameter value ("NOTFOUND" if no alias available)
        - Source description (error message if not found)

    Note:
        Searches both Well and Parameter sections as LAS files may contain
        parameters in either location depending on logging company conventions.
    """
    sections = ["Well", "Parameter"]  # Las file may have these params in either section
    try:
        mnemonic_aliases = cfg[mnemonic]
    except KeyError:
        return (
            "",
            "NOTFOUND",
            "Aliases for this value were not present in the config, perhaps it was"
            " configured to come from an online database but not found.",
        )
    for alias in mnemonic_aliases:
        for section in sections:
            if alias in las.sections[section]:
                return (
                    alias,
                    las.sections[section][alias].value,
                    las.sections[section][alias].descr,
                )
    return ("", "NOTFOUND", "An aliased value could not be determined.")


def fuzzymatch_db(las: lasio.LASFile, mdf: pd.DataFrame) -> pd.Series | None:
    """Find the best matching database record for the current LAS file.

    Performs fuzzy string matching on well names with additional numeric validation.
    Text preprocessing normalizes spacing and punctuation before comparison.
    When multiple entries achieve the same fuzzy score, numeric components are
    compared to select the correct well.

    Example matching logic:
    - Input: ["Wellname_02", "wellname 3"]
    - Without numeric check: would incorrectly match "wellname 2" with "wellname 3"
    - With numeric check: correctly matches based on extracted numbers

    Args:
        las: LAS file being processed containing well identification in temp_WELL.
        mdf: Metadata DataFrame from database containing well records with WELL column.

    Returns:
        Best matching database record as pandas Series, or None if no suitable
        match found (fuzzy score <= 80).

    Raises:
        NotImplementedError: When multiple records have identical scores and numbers.

    Note:
        TODO: Handle re-entry wells with same numeric component but different suffixes.
        Fuzzy score threshold of 80 provides good balance between precision and recall.
    """
    # Extract and normalize well name for fuzzy matching
    well = las.well.get(f"{temp_}WELL").value
    # Normalize: lowercase, replace hyphens/underscores with spaces for consistent matching
    well_norm = str(well).strip().lower().replace("-", " ").replace("_", " ")
    # Split into word components for numeric extraction
    well_parts = re.findall(r"\w+", well_norm)
    # well_txt = "-".join(well_parts[:-1])
    # Extract numeric component (typically the last part) for secondary validation
    # e.g., "wellname 02A" -> "02A", used to distinguish wells with same name
    las_well_suffix = well_parts[-1].upper()
    # well_num = re.findall(r"\d+", well)

    # Calculate fuzzy match score for each database record against normalized well name
    mdf.loc[:, "well_fuzz"] = _calc_fuzz_ratio(mdf["WELL"], well_norm)

    # Find all entries with the highest fuzzy score, and populate the numeric component of their name
    best_score = mdf["well_fuzz"].max()
    is_best_match = mdf["well_fuzz"] == best_score
    matches = mdf[is_best_match]

    if best_score < 80:
        logger.info(
            f"KnownException: No fuzzy match for {well}, nearest match was"
            f" {matches['WELL'].iloc[0]} with {float(best_score)=:.1f}.",
            exc_info=True,
            extra={
                "process_": "Skippy",
                "step_": "MetaDataCorrection - Set Header Data",
            },
        )
        return None
    else:  # A suitably high match was found, select the one with the "correct" well suffix.
        db_well_suffix = (
            mdf.loc[is_best_match, "WELL"]
            .str.extract(r"[_\s-]?(\w+)$")
            .iloc[:, 0]
            .astype(str)
        )
        mdf.loc[is_best_match, "well_suffix"] = db_well_suffix
        matches = mdf[is_best_match]
        match = matches[matches["well_suffix"] == las_well_suffix]

        if len(match) > 1:
            raise SmeIssue(
                f"More than one database entry was found for [{well}]: UBIs: {[m for m in match['UBI']]}."
                f" We cannot currently distinguish which should be used."
            ) from NotImplementedError
        return match


def _calc_fuzz_ratio(text_series: pd.Series, target_string: str) -> pd.Series:
    """Calculate fuzzy string matching scores for well name comparison.

    Uses partial ratio matching to handle variations in well name formatting.
    Normalizes text to lowercase for case-insensitive comparison.

    Args:
        text_series: pandas Series containing well names from database.
        target_string: Normalized target well name to match against.

    Returns:
        Series of fuzzy match scores (0-100) where higher values indicate
        better matches.

    Note:
        WAPIMS database typically uses spaces instead of hyphens in well names,
        which is handled by the preprocessing in fuzzymatch_db().
    """
    return text_series.str.lower().apply(lambda x: fuzz.partial_ratio(x, target_string))


def _populate_value_from_fuzzydb(
    mnemonic: str, match: pd.Series
) -> tuple[str, str | None, str | None]:
    """Extract parameter value from fuzzy-matched database record.

    Retrieves the value for a specific mnemonic from the best-matching database
    record. Handles pandas NaN values by converting them to None for consistent
    processing downstream.

    Args:
        mnemonic: Parameter name to extract from database record.
        match: Database record Series containing parameter values.

    Returns:
        Tuple containing:
        - Source mnemonic name (same as input)
        - Parameter value (None if NaN in database)
        - Description of data source and any issues

    Note:
        Database sources like WAPIMS may contain NaN values for missing parameters,
        which are converted to None to maintain consistent null handling.
    """
    value = str(match[mnemonic].item())
    descr = "Value matched from fuzzy matched database."
    if value == "nan":
        value = None
        descr = "NaN value in fuzzy matched database."
    return (mnemonic, value, descr)


def id_lookup(las: lasio.LASFile, luts: dict[str, Any] | None = None) -> lasio.LASFile:
    """Replace database ID codes with human-readable values using lookup tables.

    Converts numeric database identifiers to meaningful text values using local
    reference tables. This avoids complex database joins while providing readable
    parameter values in the final LAS file.

    Currently handles DATUM parameter conversion from WAPIMS DepthReferenceId
    (1,2,3) to standard abbreviations (EDF,EKB,ERT).

    Args:
        las: LAS file containing database ID values to be converted.
        luts: Lookup table dictionary with structure:
            {"Section": {"Mnemonic": {"id": "value"}}}.
            If None, uses hardcoded DATUM lookup table.

    Returns:
        LAS file with ID codes replaced by human-readable values.

    Raises:
        Exception: When ID value exists but is not found in lookup table.

    TODO: Add lut section to configs and input from global cfg.
    """
    # Default lookup table for WAPIMS DepthReferenceId conversion
    luts = {"Parameter": {"DATUM": {"1": "EDF", "2": "EKB", "3": "ERT"}}}
    # DATUM: In WAPIMS this is DepthReferenceId, with values DF, KB, RT
    # Maps WAPIMS DepthReferenceId (1,2,3) to drill floor/kelly bushing/rotary table

    for section in luts:
        for mnemonic, lut in luts[section].items():
            # Chain conversions: value -> float -> int -> str to handle various formats
            # e.g., "1.0" -> 1.0 -> 1 -> "1" for consistent lookup
            las_datum_val = las.sections[section].get(mnemonic).value
            if las_datum_val:
                id_value = str(int(float(las_datum_val)))
                # Lookup the human-readable name for this ID
                id_name = lut.get(id_value)
                if id_name is not None:
                    # Replace ID with readable value (e.g., "1" -> "EDF")
                    # Ensure possibly existing valid values aren't dropped if not found in LUT
                    las.sections[section].get(mnemonic).value = id_name
                elif id_value != "":
                    # Value exists but not in lookup table - this indicates data issue
                    raise Exception(
                        f"A value ({id_value}) exists for {mnemonic} that is not "
                        "referred to by the corresponding Lookup Table."
                    )
            else:
                logger.info("KnownException: A Datum reference value was not found.")

    return las


def populate_datums(
    las: lasio.LASFile,
    db_match: pd.Series | None = None,
) -> lasio.LASFile:
    """Populate elevation reference parameters based on DATUM setting.

    Uses the populated DATUM parameter to determine which elevation reference
    (EKB, ERT, EDF) to populate from database values. Removes unused elevation
    references that have "NOTFOUND" values.

    Args:
        las: LAS file with populated DATUM parameter indicating reference type.
        db_match: Database record containing DepthReferenceAboveDatum value, or None.

    Returns:
        LAS file with appropriate elevation reference populated and unused
        references removed.

    Note:
        - EKB: Elevation Kelly Bushing
        - ERT: Elevation Rotary Table
        - EDF: Elevation Drill Floor

        TODO: Define behavior when db_match is None but elevation data needed.
    """
    datum = las.params.get("DATUM").value
    if not datum:
        las.params.DATUM.value = "NOTFOUND"
    if db_match is not None:
        descr = (
            f"{las.params.get(datum).descr.split('#')[0]}"
            f"# Populated from fuzzy matched database."
        )
        las.params.get(datum).descr = descr
        las.params.get(datum).value = str(db_match["DepthReferenceAboveDatum"].item())
    else:
        pass  # TODO consider appropriate behaviour here - keep all elev fields?

    for param in ["EKB", "ERT", "EDF"]:
        if las.params.get(param).value == "NOTFOUND":
            del las.params[param]

    return las


def use_ubi_for_uwi(las: lasio.LASFile) -> lasio.LASFile:
    """Standardise well identifier to international UWI format.

    Replaces WAPIMS-specific "UWI" identifier with the international standard
    UWI (Unique Well Identifier) stored in the UBI parameter. This ensures
    compatibility with international well identification standards.

    Args:
        las: LAS file containing UBI parameter with international standard UWI.

    Returns:
        LAS file with UWI parameter updated to international standard format.

    Note:
        WAPIMS uses a local "UWI" system that differs from international standards.
        The UBI parameter contains the proper international UWI format.
    """
    las.well.UWI = las.well.UBI.value
    return las


class HarmoniseParams(Step):
    """Standardise LAS file parameters according to expert configuration.

    This processing step harmonises the Parameter, Well, and Version sections
    of LAS files to ensure consistent structure and content. It populates
    configured parameters from multiple sources: database lookups, existing
    values, and parameter aliases.

    The expert configuration defines the preferred set of mnemonics, units,
    and descriptions. The step aims to populate as many configured parameters
    as possible while maintaining data provenance and handling missing values
    appropriately.

    Processing workflow:
    1. Prepare headers with temporary prefixes
    2. Fuzzy match against database records
    3. Populate values from database, existing data, or aliases
    4. Convert database ID codes to readable values
    5. Handle special cases like datum references and well identifiers

    Attributes:
        input_: LAS file object to be harmonised.
        global_cfg: Global configuration containing expert_config and database_df.
    """

    def canhandle(self, input_: lasio.LASFile, global_cfg: dict[str, Any]) -> bool:
        """Validate input requirements for parameter harmonisation.

        Ensures the input is a valid LAS file and that expert configuration
        contains the required Sections mapping for parameter standardization.

        Args:
            input_: LAS file object to validate.
            global_cfg: Global configuration dictionary that must contain
                expert_config with Sections mapping.

        Returns:
            True if input can be processed, False otherwise.

        Note:
            Logs warning with specific check failures and filename when
            validation fails to assist with troubleshooting.
        """
        check = {
            "Input is valid": isinstance(input_, lasio.LASFile),
            "Parameter config exists": "Sections" in global_cfg["expert_config"]
            and isinstance(global_cfg["expert_config"]["Sections"], dict),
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

    def run(self) -> lasio.LASFile | None:
        """Execute parameter harmonisation workflow.

        Applies expert configuration standards to standardise parameter sections.
        Integrates database matching, value population, ID lookup, and special
        handling for datum references and well identifiers.

        Returns:
            Harmonised LAS file with standardised parameters, or None if
            processing fails due to configuration or data issues.

        Note:
            All exceptions are logged with full context including step name,
            input filename, and error details for debugging.
        """
        # Extract configuration and database from global settings
        config: dict = self.global_cfg["expert_config"]
        db_df: pd.DataFrame = self.global_cfg.get("database_df", None)
        try:
            # Execute harmonisation workflow
            las = prepare_headers(self.input_, config)
            las = populate_critical_mnemonics(las, self.global_cfg["input_"])
            db_match = fuzzymatch_db(las, db_df)  # May return None if no match
            las = populate_values(las, config, db_match)
            las = id_lookup(las, luts=None)  # Convert database IDs to readable values
            las = populate_datums(las, db_match)  # Handle elevation references
            las = use_ubi_for_uwi(las)  # Standardise well identifier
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
        """Save the harmonised LAS file with standardised parameters.

        Saves the processed LAS file containing harmonised parameter sections
        to the configured output directory using the standard save_las function.
        """
        # Save harmonised LAS file to output directory
        save_las(self.output, self.name, self.global_cfg)
