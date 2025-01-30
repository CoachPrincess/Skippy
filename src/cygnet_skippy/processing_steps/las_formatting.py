import lasio
from pathlib import Path

import geo_digital_tools as gdt
from geo_digital_tools.cygnet import Step


class SafeReadLas(Step):
    def canhandle(self, input: Path, globals: dict) -> bool:
        """
        This fucntion insures This processing step expects a path input and requires no globals.

        Args:
            input : This is a path object that is read in using lasio.
            globals : This is a dictionary inherited from the parent class and is unused.

        Returns:
            result : bool indicating if the input can be handled by this step.
        """
        # we only append false in the event a condition is met that means we can't run the step
        check = [True]

        # check globals
        # no globals are needed for this step

        # check inputs
        if not isinstance(input, Path):
            gdt.KnownException(f"Input : {input} was wrong type {type(input)}.")
            check.append(False)
        if "station" in str(input).lower():
            gdt.KnownException("Station files not supported.")
            check.append(False)
        if input.suffix.lower() != ".las":
            gdt.KnownException("Input is not las.")
            check.append(False)

        if all(check):
            self.input = input
            self.globals = globals
            return True
        else:
            return False

    def run(self) -> lasio.LASFile | None:
        las = None
        try:
            las = lasio.read(self.input, engine="normal")
        except Exception as e:
            gdt.KnownException(f"Encountered Error{e} when Reading file {input}.")
        return las
