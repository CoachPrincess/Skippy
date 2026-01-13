"""Define the Step to safely read a las file."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import lasio
from gswa_atratus.cygnet import Step

from gswa_skippy.steps.common import save_las

logger = logging.getLogger(__name__)


class SafeReadLas(Step):
    """Safely read and validate LAS files from filesystem.

    This initial processing step reads LAS files using lasio while performing
    validation checks to ensure file compatibility with the Skippy processing
    pipeline. It filters out unsupported file types (e.g., station files) and
    validates file format before proceeding with harmonisation.

    Attributes:
        input_: Path object pointing to the LAS file to be read.
        global_cfg: Global configuration dictionary containing expert_config.
    """

    def canhandle(self, input_: Path, global_cfg: dict[str, Any]) -> bool:
        """Validate that input file is a readable LAS file suitable for processing.

        Performs validation checks to ensure the file is a valid LAS file and not
        an unsupported type (e.g., station files). Validates both the file path
        and global configuration requirements.

        Args:
            input_: Path object to the LAS file to be validated and read.
            global_cfg: Global configuration dictionary that must contain
                expert_config for downstream processing steps.

        Returns:
            True if all validation checks pass and file can be processed,
            False otherwise.

        Note:
            Logs specific validation failures including missing configuration,
            incorrect file types, or unsupported file formats to assist with
            troubleshooting.
        """
        # we only append false in the event a condition is met that means we can't run the step
        check = [True]

        # check global_cfg
        required_global_keys = ["expert_config"]
        required_global_types = [dict]
        for k, t in zip(required_global_keys, required_global_types):
            if k in global_cfg.keys():
                if not isinstance(global_cfg[k], t):
                    logger.critical(f"KnownException: Global : {k} was wrong type {t}.")
                    check.append(False)
            else:
                logger.critical(f"KnownException: Global : {k} missing.")
                check.append(False)

        # check inputs
        if not isinstance(input_, Path):
            logger.critical(
                f"KnownException: {input_} was wrong type [{type(input_)}].",
                exc_info=True,
                extra={
                    "process_": "Skippy",
                    "step_": type(self).__name__,
                    "input_": global_cfg["input_"].name,
                },
            )
            check.append(False)
        if "station" in str(global_cfg["input_"].name).lower():
            logger.critical(
                "KnownException: Station files not supported.",
                exc_info=True,
                extra={
                    "process_": "Skippy",
                    "step_": type(self).__name__,
                    "input_": global_cfg["input_"].name,
                },
            )
            check.append(False)
        if input_.suffix.lower() != ".las":
            logger.critical(
                "KnownException: Input filepath is not a .las file.",
                exc_info=True,
                extra={
                    "process_": "Skippy",
                    "step_": type(self).__name__,
                    "input_": global_cfg["input_"].name,
                },
            )
            check.append(False)

        if all(check):
            self.input_ = input_
            self.global_cfg = global_cfg
            return True
        else:
            return False

    def run(self) -> lasio.LASFile | None:
        """Read and parse LAS file using lasio library.

        Attempts to read the LAS file using lasio's normal engine and returns
        the parsed LAS object for downstream processing. Any parsing errors are
        logged with full context for troubleshooting.

        Returns:
            Parsed LAS file object if successful, None if reading or parsing fails.

        Note:
            Uses lasio's "normal" engine for standard LAS file parsing. All
            exceptions during file reading are logged with step name and input
            filename for debugging.
        """
        try:
            las = lasio.read(self.input_, engine="normal")
            return las
        except Exception as exc:
            self.logger.critical(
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
        """Save the read LAS file to output directory.

        Saves the successfully read and validated LAS file to the configured
        output directory using the standard save_las function.
        """
        save_las(self.output, self.name, self.global_cfg)
