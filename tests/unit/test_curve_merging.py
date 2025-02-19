from types import SimpleNamespace
import lasio
import pytest

import cygnet_skippy.processing_steps.curve_merging as curve_merging

@pytest.mark.skip("Not implemented")
class TestRun:
    """Test functions called in curve_merging.run()."""
    def test_correct_curves(lasfile: lasio.LASFile, config: dict):
        """Test correct_curves, which is the run function of curve merging Step."""
        corrected_las = curve_merging.correct_curves(lasfile, config)

        assert corrected_las.curves

@pytest.mark.skip("Not implemented")
def test_save(lasfile, tmp_path):
    """Test save method of curve merging Step."""
    name = "las_dir"
    input__name = "my_test_input.las"
    curve_merging._save(
        output=lasfile,
        name=name,
        cfg={
            "expert_config": {"save_location": tmp_path},
            "input_": SimpleNamespace(name=input__name),
        },
    )

    assert (tmp_path / name / input__name).exists(), "File was not saved."
    try:
        lasio.LASFile(tmp_path / name / input__name)
    except:
        pytest.fail("Saved las file could not be read by lasio.")


