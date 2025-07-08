"""Define the Step to safely read a las file."""

import logging
from pathlib import Path

import geo_digital_tools as gdt
import lasio
from geo_digital_tools.cygnet import Step

from cygnet_skippy.steps.common import save_las

logger = logging.getLogger(__name__)


class SafeReadLas(Step):
    """Read LAS files while handling file errors."""

    def canhandle(self, input_: Path, global_cfg: dict) -> bool:
        """Input to this step must be a Path. Requires no global_cfg.

        Args:
            input_ : This is a path object that is read in using lasio.
            global_cfg : This is a dictionary inherited from the parent class and is unused.

        Returns:
            bool indicating if the input can be handled by this step.
        """
        # we only append false in the event a condition is met that means we can't run the step
        check = [True]

        # check global_cfg
        required_global_keys = ["expert_config"]
        required_global_types = [dict]
        for k, t in zip(required_global_keys, required_global_types):
            if k in global_cfg.keys():
                if not isinstance(global_cfg[k], t):
                    logger.info(f"KnownException: Global : {k} was wrong type {t}.")
                    check.append(False)
            else:
                logger.info(f"KnownException: Global : {k} missing.")
                check.append(False)

        # check inputs
        if not isinstance(input_, Path):
            logger.info(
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
            logger.info(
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
            logger.info(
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
        """Read a LAS file and log any errors."""
        try:
            las = lasio.read(self.input_, engine="normal")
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
