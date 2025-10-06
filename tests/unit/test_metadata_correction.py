"""Tests for metadata correction functionality.

This module contains unit tests for the metadata correction and harmonisation
components of the Skippy processing pipeline.
"""

from types import SimpleNamespace

import lasio
import pytest

import cygnet_skippy.steps.harmonise_curves as harmonise_curves


@pytest.mark.skip("Not implemented")
class TestRun:
    """Test suite for HarmoniseCurves step execution."""

    def test_del_low_rank_curves(self, lasfile: lasio.LASFile, config: dict) -> None:
        """Verify del_low_rank_curves removes redundant lower-ranked curves.

        Args:
            lasfile: Pytest fixture providing a loaded LAS file object.
            config: Pytest fixture providing expert configuration dictionary.

        Note:
            This test is currently skipped pending full implementation.
        """
        harmonise_curves.del_low_rank_curves(lasfile, config["meta_alias"])

        assert False

    def test_set_curve_mnemonic(self, lasfile: lasio.LASFile, config: dict) -> None:
        """Verify set_curve_mnemonic renames curves to preferred aliases.

        Args:
            lasfile: Pytest fixture providing a loaded LAS file object.
            config: Pytest fixture providing expert configuration dictionary.

        Note:
            This test is currently skipped pending full implementation.
        """
        harmonise_curves.set_curve_mnemonic(lasfile, config["meta_alias"])

        assert False

    def test_set_curve_descriptions(self, lasfile: lasio.LASFile, config: dict) -> None:
        """Verify set_curve_descriptions updates curve metadata correctly.

        Args:
            lasfile: Pytest fixture providing a loaded LAS file object.
            config: Pytest fixture providing expert configuration dictionary.

        Note:
            This test is currently skipped pending full implementation.
        """
        harmonise_curves.set_curve_descriptions(lasfile, config["descriptions"])

        assert False


@pytest.mark.skip("Not implemented")
def test_gen_file_name(lasfile: lasio.LASFile) -> None:
    """Verify gen_file_name creates correct filesystem-safe filename.

    Args:
        lasfile: Pytest fixture providing a loaded LAS file object.

    Note:
        This test is currently skipped pending full implementation.
    """
    file_name = harmonise_curves.gen_file_name(lasfile)
    assert file_name == "ANY_ET_AL_OIL_WELL__12__1670.0-1660.0__M__-0.125.las"
