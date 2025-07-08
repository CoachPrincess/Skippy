import logging
import re

import lasio
import pandas as pd
from geo_digital_tools.cygnet import Step

from cygnet_skippy.steps.common import save_las

logger = logging.getLogger(__name__)


def _merge_curve_indices(las_df: pd.DataFrame, indexed_curves: list[str]) -> pd.Series:
    """Merge curve indices in las_df.

    This function is called when there are columns (curves) that share a curve name,
    but have different indices (indicated by a numeric suffix) .

    Args:
        las_df: LAS file dataframe containing related curves with indices.
        indexed_curves: List of Column names, i.e. curves, that are related

    Returns:
        Series object, with missing values the base curve ("COL") inputed from
        related curves (e.g. "COL:01").

    Hint:
        indexed_curves could be from las_df.columns.to_list() = ['COL','COL:1','COL:2']
    """
    merged_column = las_df[indexed_curves[0]].astype("float64")
    # the result of this loop is a single updated column with the curve_parent as the string
    for curve in indexed_curves[1:]:
        merged_column = merged_column.combine_first(las_df[curve])

    return merged_column


def correct_curves(las: lasio.LASFile, config: dict) -> lasio.LASFile:
    """Delete redundant curves in LAS File, but preserve the best available curve data at each depth.

    Curves that should be kept are those that contain the highest quality information,
    as defined by the config. If information is missing in the higher quality curve
    but available in lower ranked curves, it is copied into the returned curves.

    Args:
        las: Input LASfile
        config: Configuration for correction process. Must contain ["Sections"]["Curve_alias"] field.

    Returns:
        LASfile containing best available quality curve data.
    """
    # extract the dataframe and config
    alias_config: dict[str] = config["Sections"]["Curve_alias"]
    # ensure consistent column case
    las_df = las.df().copy(deep=True)
    index_name = las_df.index.name  # Index name should be "DEPTH" by now.
    las_df.reset_index(inplace=True)  # Convert first curve from index to column
    cols = las_df.columns.tolist()
    las_df.columns = [name.upper() for name in cols]

    final_columns: list[pd.Series] = []
    for preferred_alias in alias_config.keys():
        preferred_alias = preferred_alias.upper()
        re_string = "^" + re.escape(preferred_alias) + r"[:\-_]?[0-9]+$"
        p = re.compile(re_string)

        # TODO make sure this list is in correct order
        indexed_curves: list[str] = [
            c for c in cols if c != preferred_alias and p.match(c)
        ]

        if preferred_alias in cols:
            # The preferred curve already exists, drop any redundant mergeable columns.
            # e.g. cols == ["DEPTH", "DEPTH:01", ...]  # [DEPTH:01, etc], will be dropped
            selected_col = las_df[preferred_alias]
            final_columns.append(selected_col)
        elif preferred_alias not in cols and len(indexed_curves) > 1:
            # Need to merge the curves with different indices.
            # e.g. cols == ["DEPTH:01", "DEPTH-2", ...]  # will merge "DEPTH" cols
            merged_column = _merge_curve_indices(las_df, indexed_curves)
            merged_column.rename(preferred_alias, inplace=True)
            final_columns.append(merged_column)
        elif preferred_alias not in cols and len(indexed_curves) == 1:
            # The preferred alias is not present, but an indice is.
            # e.g. cols == ["DEPTH:01", ...]  # Use the only available "DEPTH" col
            # TODO could this be handled implicitly in _merge_curve_indices?
            selected_col = las_df[indexed_curves[0]]
            final_columns.append(selected_col)
        else:
            # NOTE break is wrong here as it causes a bug
            # TODO raise bug card detailing this @luke plz remind my current headspace is . . . . dynamic
            # FIXME in effect as soon as this condition is met all subsequent columns are skipped = bad
            pass  # It's a curve alias that is irrelevant here.

    result_df = pd.concat(final_columns, axis=1)
    result_df.set_index(index_name, inplace=True)

    # Replace Curves in LAS file, preserve other file metadata
    for curve in las.curves[:]:
        las.delete_curve(curve.mnemonic)
    las.set_data_from_df(result_df)

    return las


class MergeCurves(Step):
    """Merge curves within a LAS file, deleting lower quality curves."""

    def canhandle(self, input_, global_cfg: dict) -> bool:
        """Merge Curves requires a LAS file, and 'meta_alias' config key."""
        check = {
            "Input is valid": isinstance(input_, lasio.LASFile),
            "Config exists": "expert_config" in global_cfg.keys()
            and "Curve_alias" in global_cfg["expert_config"]["Sections"],
        }

        if all(check.values()):
            self.input_ = input_
            self.global_cfg = global_cfg
            return True
        else:
            self.logger.info(
                f"KnownException: {type(self).__name__} failed check [{check}].",
                exc_info=True,
                extra={
                    "process_": "Skippy",
                    "step_": type(self).__name__,
                    "input_": global_cfg["input_"].name,
                },
            )
            return False

    def run(self) -> lasio.LASFile | None:
        """Merge curves to preserve only the highest quality available."""
        try:
            las = correct_curves(self.input_, self.global_cfg["expert_config"])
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
