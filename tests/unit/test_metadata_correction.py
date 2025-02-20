from types import SimpleNamespace
import lasio
import pytest

import cygnet_skippy.processing_steps.harmonise_curves as harmonise_curves


@pytest.mark.skip("Not implemented")
class TestRun:
    """Test functions called in metadata_correction.run()."""

    def test_del_low_rank_curves(self, lasfile, config):
        """Test del_low_rank_curves."""
        harmonise_curves.del_low_rank_curves(lasfile, config["meta_alias"])

        assert False

    def test_set_curve_mnemonic(self, lasfile, config):
        """Test set_curve_mnemonic."""
        harmonise_curves.set_curve_mnemonic(lasfile, config["meta_alias"])

        assert False

    def test_set_curve_descriptions(self, lasfile, config):
        """Test set_curve_descriptions."""
        harmonise_curves.set_curve_descriptions(lasfile, config["descriptions"])

        assert False


@pytest.mark.skip("Not implemented")
def test_gen_file_name(lasfile):
    """Test gen_file_name."""
    file_name = harmonise_curves.gen_file_name(lasfile)
    assert file_name == "ANY_ET_AL_OIL_WELL__12__1670.0-1660.0__M__-0.125.las"
