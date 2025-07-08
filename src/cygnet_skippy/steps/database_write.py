"""Define the Step to write to a temp db."""

import logging
import os
import sqlite3
from pathlib import Path

import geo_digital_tools as gdt
import lasio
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

    def run(self) -> lasio.LASFile | None:
        """Read a LAS file and log any errors."""
        # NOTE this is lazy should be somthing defined in the parent script
        db_loc = Path(os.getcwd()) + Path("Skippy.sqlite")
        try:
            write = self.input_.df()
            write = write[["GR", "X_LOC", "Y_LOC", "Z_LOC"]]
            write_df_to_sqlite(write, db_loc, "gamma")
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


def write_df_to_sqlite(df, db_path, table_name, if_exists="append", index=False):
    """
    Write a pandas DataFrame to an SQLite database.

    Parameters:
        df (pd.DataFrame): The DataFrame to write.
        db_path (str): Path to the SQLite database file.
        table_name (str): Name of the table to write to.
        if_exists (str): What to do if the table exists. Options: 'fail', 'replace', 'append'.
        index (bool): Whether to write the index of the DataFrame.
    """
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        df.to_sql(table_name, conn, if_exists=if_exists, index=index)
    finally:
        conn.close()
