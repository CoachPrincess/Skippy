from cygnet_skippy.processing_steps.las_formatting import safe_read_las
from cygnet_skippy.processing_steps.curve_merging import correct_curves

# from cygnet_skippy.processing_steps.unit_convert import correct_units
from cygnet_skippy.processing_steps.metadata_correction import correct_meta_data

from pathlib import Path
import sqlalchemy as sqla
import pandas as pd
import geo_digital_tools as gdt
import lasio


class CygnetDataSelection:
    """
    This class is to used to define rules as to the valid targets of this harmonisation code.
    """

    def __init__(self, path_list: list[Path]):

        self.valid_inputs = []

        for path in path_list:
            if path.suffix.low() == ".las" and "station" not in path.name.lower():
                self.valid_inputs.append(path)


class Cygnet:
    """This class is to used to define the order of operations for processing steps."""

    def __init__(
        self,
        data: CygnetDataSelection,
        engine: sqla.Engine = None,
        metadata: sqla.MetaData = None,
    ):
        self.data = data
        self.issues = []
        self.engine = engine
        self.metadata = metadata

        self._params_table = pd.DataFrame()
        self._well_table = pd.DataFrame()
        self._curves_table = pd.DataFrame()
        self._data_table = pd.DataFrame()

    @property
    def params_table(self):
        return self._params_table

    @params_table.setter
    def params_table(self, new_value):
        self._params_table = pd.concat([self._params_table, new_value])
        gdt.insert(self.engine, "skippy.params", self._params_table)

    def run(self):
        """All Cygnets will have this method to control execute over valid data."""
        for file in self.data:
            outcome_1 = safe_read_las(file)
