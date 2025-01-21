import lasio
from pathlib import Path
from cygnet_skippy.utils.exceptions import exception_handler, KnownException
from cygnet_skippy.processing_steps import Step


class SafeReadLas(Step):
    def __init__(self, step_name, data, isDependencySuccessful=False, save_stage=False):
        super().__init__(step_name, data, isDependencySuccessful, save_stage=save_stage)
        if save_stage:
            self.optional_save()

    def execute(self):
        for d in self.data:
            try:
                las = lasio.read(d, engine="normal")
                self.data_out.append(las)
            except:
                message = f"{self.name} - {d.name} - Failed to Read"
                KnownException(message)
                self.step_errors.append(message)

    def optional_save(self):
        save_location = Path(self.name)
        save_location.mkdir(parents=True, exist_ok=True)

        for d in self.data_out:
            try:
                new_name = save_location / d.name
                d.write(str(new_name), version=2.0)
            except Exception as e:
                KnownException(f"{file.name} - Failed to Write {str(e)}")
