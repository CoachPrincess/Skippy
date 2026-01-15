"""Define the Step to write to a temp db."""

import logging
import sqlite3
from pathlib import Path
from typing import Any

import lasio
import pandas as pd
from gswa_atratus.cygnet import Step

logger = logging.getLogger(__name__)


class WritetoDatabase(Step):
    """Write processed LAS data to SQLite database.

    This final processing step extracts key logging curves (GR, X_LOC, Y_LOC, Z_LOC)
    from the harmonised LAS file and writes them to a SQLite database for analysis.
    The database provides a structured format for querying and analyzing multiple
    wells' gamma ray and positional data.

    Attributes:
        input_: LAS file object containing processed logging data.
        global_cfg: Global configuration dictionary with output directory settings.
    """

    def canhandle(self, input_: lasio.LASFile, global_cfg: dict[str, Any]) -> bool:
        """Check if input can be processed for database writing.

        This step accepts any valid LAS file input and does not perform specific
        validation checks, as it is designed as the final processing step.

        Args:
            input_: LAS file object containing processed logging data.
            global_cfg: Global configuration dictionary containing output directory
                and other processing settings.

        Returns:
            Always returns True as this final step accepts all inputs.

        Note:
            No specific input validation is performed at this stage since
            previous steps have already validated and processed the data.
        """
        # Accept all inputs - no validation checks for this final processing stage
        check = {"This has no checks": True}

        if all(check.values()):
            self.input_ = input_
            self.global_cfg = global_cfg
            return True
        else:
            return False

    def run(self) -> bool | None:
        """Extract key curves from LAS file and write to SQLite database.

        Extracts gamma ray (GR) and spatial location curves (X_LOC, Y_LOC, Z_LOC)
        from the processed LAS file and writes them to the 'gamma' table in the
        output SQLite database. Each record includes the UWI identifier for
        multi-well analysis.

        Returns:
            True if database write succeeds, None if an exception occurs.

        Note:
            Creates the output directory if it doesn't exist. The SQLite database
            is named 'Skippy.sqlite' and uses append mode to accumulate data from
            multiple processed wells.
        """
        out_dir = Path(self.global_cfg.get("output_dir"))
        out_dir.mkdir(exist_ok=True, parents=True)
        db_loc = out_dir / "Skippy.sqlite"
        try:
            # Convert LAS file to DataFrame for database operations
            df = self.input_.df()
            # Add UWI identifier to link data to specific well
            df["UWI"] = self.input_.well.UWI.value
            # Select only the curves needed for gamma ray and spatial analysis
            df = df[["UWI", "GR", "X_LOC", "Y_LOC", "Z_LOC"]]
            # Write the data to SQLite database in append mode
            write_df_to_sqlite(df, db_loc, "gamma")
            return True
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


def write_df_to_sqlite(
    df: pd.DataFrame,
    db_path: Path,
    table_name: str,
    if_exists: str = "append",
    index: bool = False,
) -> None:
    """Write a pandas DataFrame to an SQLite database.

    Establishes a connection to the SQLite database and writes the DataFrame
    to the specified table. Handles connection cleanup automatically to prevent
    database locks and ensures data integrity.

    Args:
        df: DataFrame containing the data to write to the database.
        db_path: Path to the SQLite database file (will be created if it doesn't exist).
        table_name: Name of the table to write data to.
        if_exists: Action when table exists. Options: 'fail', 'replace', 'append'.
            Defaults to 'append' for accumulating multi-well data.
        index: Whether to include the DataFrame index as a database column.
            Defaults to False.

    Note:
        Uses a try-finally block to ensure database connection is properly closed
        even if an error occurs during the write operation.
    """
    # Establish SQLite database connection
    conn = sqlite3.connect(db_path)
    try:
        # Write DataFrame to specified table with given parameters
        df.to_sql(table_name, conn, if_exists=if_exists, index=index)
        logger.debug(f"Wrote test database to {db_path}.")
    finally:
        # Always close connection to prevent database locks
        conn.close()
