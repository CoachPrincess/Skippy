from cygnet_skippy import CygnetDataSelection


class Step:
    def __init__(
        self,
        step_name: str,
        data: CygnetDataSelection,
        isDependencySuccessful: bool = False,
        save_stage: bool = False,
    ):
        self.name = step_name
        self.data_in = data
        self.data_out = []
        self.isDependencySuccessful = False
        self.success = False
        self.step_errors = []

    def execute(self):
        pass
