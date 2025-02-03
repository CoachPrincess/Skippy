import re
from pathlib import Path

import geo_digital_tools as gdt
import lasio
import pandas as pd
from geo_digital_tools.cygnet import Step


def merge_curve_family(las_df: pd.DataFrame, mergeable_list: list[str]) -> pd.Series:
    """Merge curves that are related (indicated by a numeric suffix) in las_df.

    This function is called when there are columns (curves) that are mergable.

    Args:
        las_df: LAS file dataframe containing related curves with numeric suffixes
        mergeable_list: List of Column names, i.e. LAS curves, that are related

    Returns:
        Series object, with missing values the base curve ("COL") inputed from child curves (e.g. "COL:1").

    Hint:
        mergable_list could be from las_df.columns.to_list() = ['COL','COL:1','COL:2']
    """
    merged_column = pd.Series(dtype="float64")

    # the result of this loop is a single updated column with the curve_parent as the string
    for i, curve in enumerate(mergeable_list):
        if i == 0:
            merged_column = las_df[curve].combine_first(las_df[mergeable_list[i + 1]])
        if i > 0 and i < len(mergeable_list) - 1:
            merged_column = merged_column.combine_first(las_df[mergeable_list[i + 1]])

    return merged_column


def correct_curves(las: lasio.LASFile, config: dict) -> lasio.LASFile:
    """Delete all curves in LAS File, preserving only those that should be kept.

    Curves that should be kept are those that contain the highest quality information,
    as defined by the config. If information is missing in the higher quality curve
    but available in lower ranked curves, it is copied into the returned curves.

    Args:
        las: LASfile
        config: Configuration for correction process. Must contain meta_alias field.

    Returns:
        LASfile containing best available quality curve data.
    """
    # extract the dataframe and config
    alias_config: dict = config["meta_alias"]
    # ensure consistent column case
    las_df = las.df().copy(deep=True)
    las_df.reset_index(inplace=True)  # Convert first curve from index to column
    cols = las_df.columns.tolist()
    las_df.columns = [name.upper() for name in cols]

    # perform the modifications
    final_columns: list[pd.Series] = []
    for parent_list in alias_config.values():
        for parent in parent_list:
            curve_parent = parent.upper()
            re_string = f"^{curve_parent}[:-_]?[0-9]+$"
            p = re.compile(re_string)

            # TODO make sure this list is in correct order
            mergeable_list = [
                c for c in cols if c != curve_parent and p.match(c) is not None
            ]

            # if the parent exists select and drop all other cols
            if curve_parent in cols:
                selected_col = las_df[curve_parent]
                final_columns.append(selected_col)

            # there are columns that are mergable
            if curve_parent not in cols and len(mergeable_list) > 1:
                merged_column = merge_curve_family(las_df, mergeable_list)
                merged_column.rename(curve_parent, inplace=True)
                final_columns.append(merged_column)

            # if there are child columns but only one of them (ie no merge)
            if curve_parent not in cols and len(mergeable_list) == 1:
                selected_col = las_df[mergeable_list[0]]
                final_columns.append(selected_col)

            else:
                gdt.KnownException("Curve parent not present.")

    result_df = pd.concat(final_columns, axis=1)
    result_df.set_index("DEPTH", inplace=True)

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
            "Config is valid": "expert_config" in global_cfg.keys()
            and isinstance(global_cfg["expert_config"], dict),
        }

        if all(check.values()):
            self.input_ = input_
            self.global_cfg = global_cfg
            return True
        else:
            gdt.KnownException(f"{type(self).__name__} failed check [{check}].")
            return False

    def run(self):
        """Merge curves to preserve only the highest quality available."""
        output_las = correct_curves(self.input_, self.global_cfg["expert_config"])

        return output_las

    def save_method(self):
        """Save the output."""
        self.output: lasio.LASFile
        try:
            save_location = (
                Path(self.global_cfg["expert_config"]["save_location"]) / self.name
            )
            save_location.mkdir(parents=True, exist_ok=True)
            new_name = save_location / self.global_cfg["input_"].name
            self.output.write(str(new_name), version=2.0)
        except Exception as exc:
            gdt.KnownException(f"{self.input_.name} - Failed to Write {str(exc)}")
