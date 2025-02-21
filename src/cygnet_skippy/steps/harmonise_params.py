"""Harmonise the parameter section of a LAS file."""

import itertools
import logging
from pathlib import Path
from typing import Any

import geo_digital_tools as gdt
import lasio
from geo_digital_tools.cygnet import Step

from cygnet_skippy.steps.common import save_las

logger = logging.getLogger(f"{__name__}")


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


def configure_headers(
    las: lasio.LASFile,
    cfg: dict,
    temp_: str = "temp_",  # Note 5 char len is hardcoded for temp_ removal.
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
        temp_: String to use as mnemonic placeholder.
            NOTE: If a las file is written, it will be converted to UPPERCASE when re-read.
    """
    for section, mnemonics in cfg["Sections"].items():
        if section == "Curve_alias":
            continue  # Curves are handled in a separate step.
        for mnemonic in mnemonics:
            prior_value = las.sections[section].get(mnemonic, "").value

            temp_section = las.sections[section].get(f"{temp_}{mnemonic}", add=True)
            temp_section.value = prior_value
            temp_section.unit = cfg["Units"].get(mnemonic, "")
            temp_section.descr = cfg["Descriptions"].get(mnemonic, "")

            if prior_value:  # Item no longer required
                del las.sections[section][mnemonic]
                temp_section.mnemonic = mnemonic

    # DLM is handled by lasio in a generally useful way, but can break things here.
    try:
        las.version[f"temp_DLM"].value = "SPACE"
        las.version[f"temp_DLM"].mnemonic = "DLM"
    except KeyError:  # DLM wasn't included in input las. Explicitly include it.
        pass

    las.write("test_output.LAS")
    return las


def populate_values(las: lasio.LASFile, cfg: dict) -> None:
    """Find suitable values to fill empty items in las.

    This function iterates through the now populated las file (after
    configure_headers()) and moves the most suitable values into the item.

    Use las.params[:] if you are going to delete params while iterating.

    NOTE: lowercase temp_ means file hasn't been written out since configure_headers.
    """
    for las_item in las.params[::-1]:  # Reverse so we consume the temp_ items first
        if "temp_" in las_item.mnemonic:
            las_item.value = _populate_value(las, las_item, cfg)
            las_item.mnemonic = las_item.mnemonic[5:]  # trim "temp_" off.
        else:
            del las_item


def _populate_value(las: lasio.LASFile, las_item: lasio.HeaderItem, cfg: dict) -> Any:
    alias_count = 0
    for alias in cfg[las_item.mnemonic[5:]]:
        if alias in las.params:
            las_item.value = las.params[alias].value
            alias_count += 1
            if alias_count > 1:
                raise NotImplementedError(
                    f"Multiple alias options found for {alias}, requires SME config."
                )
    return las_item.value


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
            logger.warning(
                "%s did not pass input checks [%s] for file %s",
                type(self).__name__,
                check,
                global_cfg["input_"].name,
            )
            return False

    def run(self):
        """Assert expert configured standards on the Parameter section of a LAS file."""
        config = self.global_cfg["expert_config"]
        output = configure_headers(self.input_, config)
        self.output = apply_descriptions(output, config)

        return self.output

    def save_method(self):
        """Save the output."""
        save_las(self.output, self.name, self.global_cfg)


if __name__ == "__main__":
    import json

    file_ref = Path(r"C:\workplace\repos\GDI_C001_skippy\test_sections.LAS")
    las = lasio.LASFile(file_ref)
    cfg_p = Path(r"configs\skippy_expert_config.json")
    cfg = json.loads(cfg_p.read_text())

    las = configure_headers(las, cfg)
    # output = apply_descriptions(las, descr_cfg)

    print("Done")
