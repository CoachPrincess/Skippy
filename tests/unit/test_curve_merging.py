"""Tests for curve merging functionality.

This module contains unit tests for the curve merging and consolidation
components of the Skippy processing pipeline.
"""

from types import SimpleNamespace

import lasio
import pytest

import cygnet_skippy.steps.merge_curves as merge_curves


@pytest.mark.skip("Not implemented")
class TestRun:
    """Test suite for MergeCurves step execution."""

    def test_correct_curves(self, lasfile: lasio.LASFile, config: dict) -> None:
        """Verify correct_curves merges indexed curve variants successfully.

        Tests the core curve merging logic that consolidates indexed variants
        (e.g., GR, GR:1, GR:2) into single curves while preserving data quality.

        Args:
            lasfile: Pytest fixture providing a loaded LAS file object.
            config: Pytest fixture providing expert configuration dictionary.

        Note:
            This test is currently skipped pending full implementation.
        """
        corrected_las = merge_curves.correct_curves(lasfile, config)

        assert corrected_las.curves


@pytest.mark.skip("Not implemented")
def test_save(lasfile: lasio.LASFile, tmp_path) -> None:
    """Verify save method correctly writes merged LAS file to disk.

    Args:
        lasfile: Pytest fixture providing a loaded LAS file object.
        tmp_path: Pytest fixture providing temporary directory path.

    Note:
        This test is currently skipped pending full implementation.
    """
    name = "las_dir"
    input__name = "my_test_input.las"
    merge_curves._save(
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
