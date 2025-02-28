from types import SimpleNamespace
import lasio
import pytest

import cygnet_skippy.processing_steps.metadata_correction as metadata_correction


@pytest.mark.skip("Not implemented")
class TestRun:
    """Test functions called in metadata_correction.run()."""

    def test_del_low_rank_curves(self, lasfile, config):
        """Test del_low_rank_curves."""
        metadata_correction.del_low_rank_curves(lasfile, config["meta_alias"])

        assert False

    def test_set_curve_mnemonic(self, lasfile, config):
        """Test set_curve_mnemonic."""
        metadata_correction.set_curve_mnemonic(lasfile, config["meta_alias"])

        assert False

    def test_set_curve_descriptions(self, lasfile, config):
        """Test set_curve_descriptions."""
        metadata_correction.set_curve_descriptions(lasfile, config["descriptions"])

        assert False


@pytest.mark.skip("Not implemented")
def test_gen_file_name(lasfile):
    """Test gen_file_name."""
    file_name = metadata_correction.gen_file_name(lasfile)
    assert file_name == "ANY_ET_AL_OIL_WELL__12__1670.0-1660.0__M__-0.125.las"
