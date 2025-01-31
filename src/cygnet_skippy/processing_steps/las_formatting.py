"""Define the Step to safely read a las file."""

from pathlib import Path

import geo_digital_tools as gdt
import lasio
from geo_digital_tools.cygnet import Step


class SafeReadLas(Step):
    """Read LAS files while handling file errors."""

    def canhandle(self, input_data: Path, global_cfg: dict) -> bool:
        """Input to this step must be a Path. Requires no global_cfg.

        Args:
            input_data : This is a path object that is read in using lasio.
            global_cfg : This is a dictionary inherited from the parent class and is unused.

        Returns:
            result : bool indicating if the input can be handled by this step.
        """
        # we only append false in the event a condition is met that means we can't run the step
        check = [True]

        # check global_cfg
        required_global_keys = ["expert_config"]
        required_global_types = [dict]
        for k, t in zip(required_global_keys, required_global_types):
            if k in global_cfg.keys():
                if not isinstance(global_cfg[k], t):
                    gdt.KnownException(f"Global : {k} was wrong type {t}.")
                    check.append(False)
            else:
                gdt.KnownException(f"Global : {k} missing.")
                check.append(False)

        # check inputs
        if not isinstance(input_data, Path):
            gdt.KnownException(
                f"Input : {input_data} was wrong type {type(input_data)}."
            )
            check.append(False)
        if "station" in str(input_data.name).lower():
            gdt.KnownException("Station files not supported.")
            check.append(False)
        if input_data.suffix.lower() != ".las":
            gdt.KnownException("Input filepath is not a .las file.")
            check.append(False)

        if all(check):
            self.input = input_data
            self.global_cfg = global_cfg
            return True
        else:
            return False

    def run(self) -> lasio.LASFile | None:
        """Read a LAS file and log any errors."""
        try:
            las = lasio.read(self.input, engine="normal")
            return las
        except Exception as exc:
            gdt.KnownException(f"Exception when reading file {self.input}, {exc}")
            return None

    def save_method(self):
        """Save the output."""
        self.output: lasio.LASFile
        try:
            save_location = (
                Path(self.global_cfg["expert_config"]["save_location"]) / self.name
            )
            save_location.mkdir(parents=True, exist_ok=True)
            new_name = save_location / self.global_cfg["input"].name
            self.output.write(str(new_name), version=2.0)
        except Exception as exc:
            gdt.KnownException(f"{self.input.name} - Failed to Write {type(exc)}")
