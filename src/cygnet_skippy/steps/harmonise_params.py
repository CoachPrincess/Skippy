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
                    new_descr=cfg["Descriptions"].get(mnemonic, "Not used"),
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
    db_match: pd.Series | None = None,
) -> lasio.LASFile:
    """Find suitable values to fill temporary items in las.

    Args:
    las: Las file being processed.
    cfg: config.
    db_match: A series in db_df that is reasonably likely to be the same well in an
            online well database - based on a set of heuristics currently limited to well name.
            Mnemonics must be configured in db_cfg.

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

                if db_match is not None and old_mnemonic in db_match:
                    # Try match in fuzzy matched database (Header is still exactly matched)
                    # NOTE: If this runs but new_value is None, it will try subsequent options.
                    new_mnemonic, new_value, old_descr = _populate_value_from_fuzzydb(
                        old_mnemonic, db_match
                    )

                if new_value is None and old_value != "":
                    # If we didn't get a value from db, use pre-existing header value
                    new_mnemonic = old_mnemonic
                    new_value = old_value
                    old_descr = d["old_descr"]

                if new_value is None:
                    # Hope value can be inferred from an aliased parameter
                    new_mnemonic, new_value, old_descr = _populate_value_from_alias(
                        old_mnemonic, las, cfg["Param_alias"]
                    )

                h.mnemonic = old_mnemonic  # Rename temp to original
                h.descr = (
                    d["new_descr"]
                    + f' # Source "{new_mnemonic} . {d["unit"]} {h.value}: {old_descr}"'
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


def fuzzymatch_db(las: lasio.LASFile, mdf: pd.DataFrame):
    """Identify the best matching database entry for the LAS file being processed.

    Some text-preprocessing is performed before fuzzy match value is calculated.
    An example of the well names to match is as follows:
    ["Wellname_02", "wellname 3"]. Fuzzy logic would prefer to match "wellname 2"
    with "wellname 3". Hence, we extract the numeric ID and compare those too.

    Note: TODO - reentries have the same numeric component, with a suffix.

    Args:
        las: LasFile being processed (input_)
        mdf: metadataframe: DataFrame of all las files in Database.
    """
    well = las.well.get(f"{temp_}WELL").value
    well_norm = str(well).strip().lower().replace("-", " ").replace("_", " ")
    well_parts = re.findall(r"\w+", well_norm)
    # well_txt = "-".join(well_parts[:-1])
    well_num = well_parts[-1]
    # well_num = re.findall(r"\d+", well)

    mdf.loc[:, "well_fuzz"] = _calc_fuzz_ratio(mdf["WELL"], well_norm)
    # NOTE Julie C. had mentioned extending this to include searching the file name for possible matches.

    # Find all entries with the highest fuzzy score, and populate the numeric component of their name
    well_score = mdf["well_fuzz"].max()
    is_best_match = mdf["well_fuzz"] == well_score
    mdf.loc[is_best_match, "well_num"] = (
        mdf.loc[is_best_match, "WELL"].str.extract(r"(\d+)").iloc[:, 0].astype(float)
    )
    matches = mdf[is_best_match]

    # Then, if a suitably high match is found, select the "correct" well number.
    if well_score > 80:
        match = matches[matches["well_num"] == float(well_num)]
        if len(match) > 1:
            raise NotImplementedError("Fuzzy logic is hard.")
        return match
    else:
        logger.info(
            f"KnownException: No fuzzy match for {well}, nearest match was"
            f" {matches['WELL'][0]} with {well_score=}.",
            exc_info=True,
            extra={
                "process_": "Skippy",
                "step_": "MetaDataCorrection - Set Header Data",
            },
        )
        return None


def _calc_fuzz_ratio(text_series: pd.Series, target_string: str) -> pd.Series:
    """Calculate fuzzy text match.

    WAPIMS tends to use space rather than hypen.
    """
    return text_series.str.lower().apply(lambda x: fuzz.partial_ratio(x, target_string))


def _populate_value_from_fuzzydb(
    mnemonic: str, match: pd.Series
) -> tuple[str, str | None, str | None]:
    """Use metadata from a db source like WAPIMS to search and update header information."""
    value = str(match[mnemonic].item())
    descr = "Value matched from fuzzy matched database."
    if value == "nan":
        value = None
        descr = "NaN value in fuzzy matched database."
    return (mnemonic, value, descr)


def id_lookup(las: lasio.LASFile, luts: dict | None = None):
    """Replace ID with value from local reference tables for database IDs.

    While these values could be joined from their corresponding tables on
    the online database, a local copy is easier to manage.

    Args:
        las: Las File
        luts: Dictionary containing Well and Parameter sections, with a Look-up
            table for the ID and desired replacement value for each mnemonic expected
            in that section.
            e.g. {"Well": {"Example": {"1":"eg"}}, "Parameter": {"Example": {"1":"eg2"}}}

    TODO: add lut section to configs and input from global cfg.
    """
    luts = {"Parameter": {"DATUM": {"1": "EDF", "2": "EKB", "3": "ERT"}}}
    # DATUM: In WAPIMS this is DepthReferenceId, with values DF, KB, RT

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


def populate_datums(
    las: lasio.LASFile,
    db_match: pd.Series | None = None,
):
    """Populate the EKB, ERT, and EDF fields once DATUM is populated.

    Args:
        las: LASfile.
        db_match: Matching online Database for this Well.
    """
    datum = las.params.DATUM.value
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


def use_ubi_for_uwi(las: lasio.LASFile):
    """Replace WAPIMS "UWI" (stored in UWI) with international standard UWI (stored in UBI)."""
    las.well.UWI = las.well.UBI.value
    return las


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
        config: dict = self.global_cfg["expert_config"]
        db_df: pd.DataFrame = self.global_cfg.get("database_df", None)
        try:
            las = prepare_headers(self.input_, config)
            db_match = fuzzymatch_db(las, db_df)
            las = populate_values(las, config, db_match)
            las = id_lookup(las, luts=None)
            las = populate_datums(las, db_match)
            las = use_ubi_for_uwi(las)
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
