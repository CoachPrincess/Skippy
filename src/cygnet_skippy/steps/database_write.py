"""Define the Step to write to a temp db."""

import logging
import sqlite3
from pathlib import Path

import lasio
import pandas as pd
from geo_digital_tools.cygnet import Step

logger = logging.getLogger(__name__)


class WritetoDatabase(Step):
    """Read LAS files while handling file errors."""

    def canhandle(self, input_: lasio.LASFile, global_cfg: dict) -> bool:
        """Input to this step must be a Path. Requires no global_cfg.

        Args:
            input_ : This is a path object that is read in using lasio.
            global_cfg : This is a dictionary inherited from the parent class and is unused.

        Returns:
            bool indicating if the input can be handled by this step.
        """
        # not doing any checks for this final stage.
        check = [True]

        if all(check):
            self.input_ = input_
            self.global_cfg = global_cfg
            return True
        else:
            return False

    def run(self) -> bool | None:
        """Write a LAS file and log any errors."""
        out_dir = Path(self.global_cfg.get("output_dir"))
        out_dir.mkdir(exist_ok=True, parents=True)
        db_loc = out_dir / "Skippy.sqlite"
        try:
            df = self.input_.df()
            df["UWI"] = self.input_.well.UWI.value
            df = df[["UWI", "GR", "X_LOC", "Y_LOC", "Z_LOC"]]
            write_df_to_sqlite(df, db_loc, "gamma")
            return True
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


def write_df_to_sqlite(
    df: pd.DataFrame,
    db_path: Path,
    table_name: str,
    if_exists: str = "append",
    index: bool = False,
) -> None:
    """Write a pandas DataFrame to an SQLite database.

    Parameters:
        df (pd.DataFrame): The DataFrame to write.
        db_path (str): Path to the SQLite database file.
        table_name (str): Name of the table to write to.
        if_exists (str): What to do if the table exists. Options: 'fail', 'replace', 'append'.
        index (bool): Whether to write the index of the DataFrame.
    """
    conn = sqlite3.connect(db_path)
    try:
        df.to_sql(table_name, conn, if_exists=if_exists, index=index)
        logger.debug(f"Wrote test database to {db_path}.")
    finally:
        conn.close()
