"""Harmonise the parameter section of a LAS file."""

import itertools
import logging
from pathlib import Path

import geo_digital_tools as gdt
import lasio
from geo_digital_tools.cygnet import Step

from cygnet_skippy.processing_steps.common import save_las

logger = logging.getLogger(f"{__name__}")


def configure_params(las: lasio.LASFile, cfg: dict) -> lasio.LASFile:
    """Drop unconfigured parameters and rename remaining to their preferred alias.

    This uses the param_alias config in the expert config.
    """
    in_param_count = len(las.params)

    las_params = set(las.params.keys())
    cfg_params = set(itertools.chain.from_iterable(cfg.values()))
    preferred_aliases = set(cfg.keys())

    configured_params = {p for p in las_params if p in cfg_params}
    unconfigured_params = {p for p in las_params if p not in configured_params}

    drop_param_count = len(unconfigured_params)
    logger.debug(
        f"Will delete {drop_param_count} unconfigured parameters [{unconfigured_params}]."
    )
    for param in unconfigured_params:
        las.params.__delitem__(param)
        # ix = las.params.keys().index(param)
        # las.params.pop(ix)

    # check for redundant params - keep and rename only the top rank
    # These are only configured params with names that are not preferred
    rename_params = {p for p in configured_params if p not in preferred_aliases}
    alias_lookup = invert_dict(cfg)
    rename_todo = {rp: alias_lookup[rp] for rp in rename_params}

    while rename_todo:
        param, pref_alias = rename_todo.popitem()
        if pref_alias in rename_todo.values():
            # There is more than one param to consider for the preferred alias.
            for alias in cfg[pref_alias]:
                # Check through the alias group
                if alias in rename_params:
                    las.params[alias].mnemonic = pref_alias
                    # cfg[pref_alias] is ordered by ranking, so the first match is the best.

                    # Discard any redundant aliases among those to be renamed.
                    for redundant in rename_params:
                        if redundant in cfg[pref_alias] and alias != redundant:
                            rename_todo.pop(redundant)
                            las.params.__delitem__(redundant)
                            drop_param_count += 1
                    break
        else:
            las.params[param].mnemonic = pref_alias

    if any(p for p in las.params.keys() if p not in cfg_params):
        logger.error("Unconfigured or un-renamed params still exist in las file.")

    out_param_count = len(las.params)
    if out_param_count != in_param_count - drop_param_count:
        gdt.CodeError("Count of Input vs output LAS parameters does not make sense.")
        logger.error("Parameters went unaccounted.", exc_info=True)

    return las


def invert_dict(cfg: dict) -> dict:
    """Create a {v0:k0,...,v4:k1} dictionary for dict like {k0: [v0,v1,v2], k1: [v3,v4]}."""
    inverted_dict = {}
    for key, list_ in cfg.items():
        for item in list_:
            inverted_dict[item] = key
            # inverted_dict[item] = {key: list_.index(item)}
    return inverted_dict


def apply_descriptions(las: lasio.LASFile, cfg: dict) -> lasio.LASFile:
    """Apply preferred descriptions to params that have been standardised already.

    Assumes that las has passed through drop_and_rename_params().
    """
    for param in las.params:
        param.descr = (
            cfg[param.mnemonic] + f" - Source File Mnemonic [{param.mnemonic_temp}]"
        )

    return las


class HarmoniseParam(Step):
    """Harmonise the parameter section of a LAS file."""

    def canhandle(self, input_: lasio.LASFile, global_cfg: dict) -> bool:
        """Check input_ is of appropriate type for the parameter harmonisation step."""
        check = {
            "Input is valid": isinstance(input_, lasio.LASFile),
            "Parameter config exists": "param_alias" in global_cfg["expert_config"]
            and isinstance(global_cfg["expert_config"]["param_alias"], dict),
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
        param_alias_cfg = config["param_alias"]
        descr_cfg = config["descriptions"]

        output = configure_params(self.input_, param_alias_cfg)
        self.output = apply_descriptions(output, descr_cfg)

        return self.output

    def save_method(self):
        """Save the output."""
        save_las(self.output, self.name, self.global_cfg)

