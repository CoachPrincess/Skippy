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
        required_global_keys = ["expert_config"]
        required_global_types = [dict]
        for k, t in zip(required_global_keys, required_global_types):
            if k in globals.keys():
                if not isinstance(globals[k], t):
                    gdt.KnownException(f"Global : {k} was wrong type {t}.")
                    check.append(False)
            else:
                gdt.KnownException(f"Global : {k} missing.")
                check.append(False)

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

    def save_method(self):
        """Save the output."""
        try:
            save_location = self.globals["expert_config"]["save_location"] / Path(
                self.name
            )
            save_location.mkdir(parents=True, exist_ok=True)
            new_name = save_location / self.globals["input"].name
            self.output.write(str(new_name), version=2.0)
        except Exception as e:
            gdt.KnownException(f"{self.input.name} - Failed to Write {str(e)}")
