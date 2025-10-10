Custom Steps
============

The parent Step class is defined in GSWA's geo-digital-tools package.
A custom Step can be created by subclassing this, defining its functions, and executing them in the run() method. 
An example is shown below.

.. code-block:: python

    from geo-digital-tools import Step
    from import lasio

    def substep_1(las):
        """Detail what this component of the Step does."""
        # Perform or prepare a transform
        return las
    
    def substep_2(las)
        """Detail the second component of the full Step."""
        # Finish the transform
        return las

    class MyCustomStep(Step):
    """Document the summary purpose of the Step here.."""

        def canhandle(self, input_: lasio.LASFile, global_cfg: dict[str, Any]) -> bool:
            """Specify conditions under which Step is expected to run - e.g. data or config prerequisites."""
            check = {"Data is LAS file": isinstance(input_, lasio.LASFile)}
            if all(check):
                self.input_ = input_
                self.global_cfg = global_cfg
                return True
            else:
                self.logger.warning(
                    "%s did not pass input checks [%s] for file %s",
                    type(self).__name__,
                    check,
                    global_cfg["input_"].name,
                )
                return False

        def run(self) -> lasio.LASFile | None:
            """Runs the functions that comprise the Step."""
            try:
                las = substep_1(self.input_)
                las = substep_2(las)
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
