"""Harmonise the parameter section of a LAS file."""

import json
import logging
import re

import lasio
import pandas as pd
from fuzzywuzzy import fuzz
from geo_digital_tools.cygnet import Step

from cygnet_skippy.steps.common import save_las

logger = logging.getLogger(__name__)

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
    cfg: dict,
) -> lasio.LASFile:
    """Set up the configured ~V, ~W and ~P headers with units and descriptions.

    To ensure correct ordering, all items are appended using a temp_{name}.
    1. Configured items already existing in the las will be merged here.
    2. Configured items not existing in the las will be populated later.
    3. Unconfigured items existing in the las will be deleted, after their contents
    examined for the populating process.

    Args:
        las: Lasfile, generally at the earliest processing Step.
        cfg: Expert config containing all config sections

    NOTE: If a las file is written out, it will be converted to UPPERCASE when
     re-read. (i.e. file will contain temp_, read-in as TEMP_)
    """
    for section, mnemonics in cfg["Sections"].items():
        if section == "Curve_alias":
            continue  # Curves are handled in a separate step.
        for mnemonic in mnemonics:
            prior_value = las.sections[section].get(mnemonic, "").value

            temp_section = las.sections[section].get(f"{temp_}{mnemonic}", add=True)
            temp_section.value = prior_value
            temp_section.unit = cfg["Units"].get(mnemonic, "")
            temp_section.descr = json.dumps(
                dict(
                    unit=las.sections[section].get(mnemonic).unit,
                    old_descr=las.sections[section].get(mnemonic).descr,
                    new_descr=cfg["Descriptions"].get(mnemonic, "Not used."),
                )
            )
            # We use this dictionary to rewrite a human-readable descr after further updates

    # DLM is handled by lasio in a generally useful way, but can break things here.
    try:
        las.version[f"temp_DLM"].value = "SPACE"
        las.version[f"temp_DLM"].mnemonic = "DLM"
    except KeyError:  # DLM wasn't present in input las. Lasio will include it.
        pass

    return las


def populate_values(
    las: lasio.LASFile,
    cfg: dict,
    db_df: pd.DataFrame | None = None,
    db_match: pd.Series | None = None,
) -> lasio.LASFile:
    """Find suitable values to fill temporary items in las.

    Args:
    las: Las file being processed.
    cfg: config.
    db_df: Dataframe containing database values to search to fill values. Column names
            match the mnemonic to fill, this is configured in the database_config.json
            ["statement_configs"]["mnemonics"]["eg_table_name"] section.
    db_match: A series in db_df that is reasonably likely to be the same well in an
            online well database - based on a set of heuristics currently limited to well name.

    This function iterates through the now structured las file (after
    prepare_headers()) and inserts the most suitable value into the item.

    If a db_df pd.DataFrame is provided, columns with the same name as the
    mnemonics will be used to search for values.

    NOTE: Use las.params[:] if you are going to delete params while iterating.
    NOTE: LAS files may have WELL items in PARAMETERS and vice-versa. We must search both.
    NOTE: if "temp_" is UPPERCASE in LASfile obj, it means the file has been
     written out and re-read since prepare_headers() while retaining temp_ headers.
     This is unexpected.
    """
    if db_df is not None:
        # Find the matching record in the database for this LAS file
        db_item = _match_in_database(las, db_df)

    sections = ["Version", "Well", "Parameter"]
    for section in sections:
        for h in las.sections[section][::-1]:  # Reverse consumes the temp_ items first
            if temp_ in h.mnemonic:
                temp_mnemonic = h.mnemonic
                old_mnemonic = h.mnemonic[len(temp_) :]
                d = json.loads(h.descr)

                if h.value != "":
                    # Header already has a value - we use it
                    alias = old_mnemonic
                    old_descr = d["old_descr"]
                    value = h.value  # Use existing value, and clean up below

                elif db_df is not None and old_mnemonic in db_df:
                    # Get header values from exact match in Database. Mnemonics must be configured in db_cfg.
                    alias, value, old_descr = _populate_value_from_database(
                        old_mnemonic, db_item
                    )

                    if value == "" and db_match is not None:
                        # Try match in fuzzy matched database (Header is still exactly matched)
                        alias, value, old_descr = _populate_value_from_fuzzydb(
                            old_mnemonic, db_match
                        )

                else:
                    # Hope value can be inferred from an aliased parameter
                    alias, value, old_descr = _populate_value_from_alias(
                        old_mnemonic, las, cfg["Param_alias"]
                    )

                h.mnemonic = old_mnemonic  # Rename temp to original
                h.value = value
                h.descr = (
                    d["new_descr"] + f' # Source "{alias} . {d["unit"]} : {old_descr}"'
                )

                if h.value in ["NOTFOUND", "NOTCONFIGURED"]:
                    pass
                    # logger.info(
                    #     f"KnownException: Could not determine value for {old_mnemonic}."
                    # )

            else:  # Remove the original mnemonics - this will ensure correct ordering in las file
                del las.sections[section][h.mnemonic]

    return las


def _match_in_database(
    las: lasio.LASFile,
    db_df: pd.DataFrame,
) -> pd.Series:
    """Search database result for matching ID or name, returning the first match.

    Assumes database replaces "-" with " " in names. Other normalisation remains to be seen.
    """
    for match_term in ["UWI", "UBI", "WELL"]:  # These are ordered by match quality
        matched_value: str = las.header["Well"][f"{temp_}{match_term}"].value
        if matched_value:
            # Apply string normalisation that database uses
            matched_value = str(matched_value).replace("-", " ")
            break

    match_items = db_df[db_df[match_term] == matched_value]
    if len(match_items) == 0:
        return match_items
    if len(match_items) > 1:
        logger.info(
            f"KnownException: More than one match in database for {matched_value} in {match_term}"
        )

    return match_items.iloc[0]


def _populate_value_from_database(
    mnemonic: lasio.HeaderItem, db_item: pd.Series
) -> tuple[str, str, str]:
    """Find value in pre-matched database entry to populate (overwriting) HeaderItem.

    Args:
        mnemonic: Current header being processed
        db_item: Row from database export that matched the search terms in _match_in_database().


    This can be tricky if the UWI or UBI fields aren't populated in the LAS file.
    The name may change between file and database, and require advanced fuzzy matching.
    The current match logic is prototype / proof of concept and needs improving.
    """
    if db_item.empty:
        return (
            "",
            "NOTFOUND",
            "A harmonised value could not be found in the database.",
        )
    else:
        return (mnemonic, db_item[mnemonic], "Value populated from online database.")


def _populate_value_from_alias(
    mnemonic: str,
    las: lasio.LASFile,
    cfg: dict,
) -> tuple[str, str, str]:
    """Populate a given valueless las_item using the alias look-up table in cfg.

    The alias LUT (Sections.Param_alias.{mnemonic}.{alias}) is ordered by importance,
    with earlier params being more deisred to be filled. Redundant aliases within a
    mnemonic may be captured in lower ranked mnemonics.

    Args:
        mnemonic: original mnemonic to check in prepared headers.
        las: Las file being processed.
        cfg: skippy_expert_config
    """
    sections = ["Well", "Parameter"]  # Las file may have these params in either section
    if mnemonic in ["CNTY", "API", "XCOORD", "YCOORD"]:
        return ("", "", "")  # These are expected to be blank at the end of this step.

    if mnemonic in [
        "CTRY",
        # "TD",
        "EDF",
        "EKB",
        "ERT",
        "DATUM",
        "RMFB",  # Currently AFB is the preferred alias.
    ]:  # These are TODO be developed
        return ("", "NOTCONFIGURED", "Populating this mnemonic is not yet configured.")
    mnemonic_aliases = cfg[mnemonic]
    for alias in mnemonic_aliases:
        for section in sections:
            if alias in las.sections[section]:
                return (
                    alias,
                    las.sections[section][alias].value,
                    las.sections[section][alias].descr,
                )
    return ("", "NOTFOUND", "An aliased value could not be determined.")


def fuzzymatch_db(las: lasio.LASFile, metadata_df: pd.DataFrame):
    """Identify the best matching database entry for the LAS file being processed.

    Args:
        las: LasFile being processed (input_)
        metadata_df: DataFrame of all las files in Database.

    TODO: Improve fuzzy match - e.g. Warro-03 -> Warro 4 vs Warro 03.
    TODO: UWI must match exact? i.e. one character difference in an ID is expected.
    TODO: do we use temp_ headers here? if it's been exact matched or db matched...
    """
    uwi = las.sections["Well"].get("UWI").value
    well = las.sections["Well"].get("WELL").value
    mdf = metadata_df

    # TODO we need to cross reference these values with the df and ideally find a single match.
    mdf["uwi_fuzz"] = _calc_fuzz_ratio(mdf["UWI"], uwi)
    mdf["well_fuzz"] = _calc_fuzz_ratio(mdf["WELL"], well)
    # NOTE Julie C. had mentioned extending this to include searching the file name for possible matches.
    uwi_score = mdf["uwi_fuzz"].max()
    well_score = mdf["well_fuzz"].max()

    if uwi_score > well_score:
        match = mdf.loc[mdf["uwi_fuzz"].idxmax()]
        las.sections["Well"].get("WELL").value = match["WELL"]
        las.sections["Well"].get("UWI").value = match["UWI"]
        return match
    elif well_score > 75:
        match = mdf.loc[mdf["well_fuzz"].idxmax()]
        las.sections["Well"].get("WELL").value = match["WELL"]
        las.sections["Well"].get("UWI").value = match["UWI"]
        return match
    else:
        logger.info(
            f"KnownException: No fuzzy match for {well}, nearest match was"
            f" {mdf.loc[mdf['well_fuzz'].idxmax()]} with {well_score=}.",
            exc_info=True,
            extra={
                "process_": "Skippy",
                "step_": "MetaDataCorrection - Set Header Data",
            },
        )
        return None


def _calc_fuzz_ratio(text_series: pd.Series, target_string: str) -> pd.Series:
    """Calculate fuzzy text match.

    TODO: Replace "-" with " " to match WAPIMS convention.
    """
    target_clean = re.sub(r"\s+", " ", str(target_string).strip().lower())
    return text_series.str.lower().apply(lambda x: fuzz.partial_ratio(x, target_clean))


def _populate_value_from_fuzzydb(
    mnemonic: str, match: pd.Series
) -> tuple[str, str, str]:
    """Use metadata from a db source like WAPIMS to search and update header information."""
    value = str(match[mnemonic])
    return (mnemonic, value, "Value matched from fuzzy matched database.")


class HarmoniseParams(Step):
    """Harmonise the parameter section of a LAS file.

    The expert config defines a preferred set of mnemonics to be included
    in a LAS file (Sections). The aim of this step is to create an output
    las file which contains as many of these parameters as possible, with empty
    parameters included if there is no realiable information available.
    """

    def canhandle(self, input_: lasio.LASFile, global_cfg: dict) -> bool:
        """Check input_ is of appropriate type for the parameter harmonisation step."""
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

    def run(self):
        """Assert expert configured standards on the Parameter section of a LAS file."""
        config = self.global_cfg["expert_config"]
        db_df = self.global_cfg.get("database_df", None)
        try:
            db_match = fuzzymatch_db(self.input_, db_df)
            las = prepare_headers(self.input_, config)
            las = populate_values(las, config, db_df, db_match)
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

    def save_method(self):
        """Save the output."""
        save_las(self.output, self.name, self.global_cfg)
