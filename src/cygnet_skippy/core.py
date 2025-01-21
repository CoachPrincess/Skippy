from cygnet_skippy.processing_steps.las_formatting import safe_read_las
from cygnet_skippy.processing_steps.curve_merging import correct_curves

# from cygnet_skippy.processing_steps.unit_convert import correct_units
from cygnet_skippy.processing_steps.metadata_correction import correct_meta_data


class Cygnet:
    def __init__(self, DataSelection):
        pass

    def _confirm_data(self):
        """applies a set of user defined file rules"""
        pass

    def run(self):
        matching_set = self._confirm_data()
        outcome_1 = safe_read_las()
        outcome_2 = correct_curves()
        outcome_3 = correct_meta_data()
        outcome_4 = correct_units()
        pass
