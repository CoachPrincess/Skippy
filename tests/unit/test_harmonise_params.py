"""Tests for Parameter harmonisation.

This module contains unit tests for the metadata correction and harmonisation
components of the Skippy processing pipeline.
"""

from pathlib import Path

import lasio
import pytest

import gswa_skippy.steps.harmonise_params as harmonise_params


class Test_harmonise_params:
    @pytest.mark.skip("NotImplemented")
    def test_prepare_headers(self, sample_files: Path):
        """Test for prepare_headers."""
        assert True

    def test_find_critical_mnemonics(self, sample_files: Path):
        """Test for find_critical_mnemonics."""
        las = lasio.LASFile(sample_files)
        las = harmonise_params.populate_critical_mnemonics(
            las, sample_files, ["WELL"], temp_=""
        )
        assert las.well.get("WELL").value

    @pytest.mark.skip("NotImplemented")
    def test_populate_values(self, sample_files: Path):
        """Test for populate_values."""
        assert True

    @pytest.mark.skip("NotImplemented")
    def test__populate_value_from_alias(self, sample_files: Path):
        """Test for _populate_value_from_alias."""
        assert True

    @pytest.mark.skip("NotImplemented")
    def test__calc_fuzz_ratio(self, sample_files: Path):
        """Test for _calc_fuzz_ratio."""
        assert True

    @pytest.mark.skip("NotImplemented")
    def test__populate_value_from_fuzzydb(self, sample_files: Path):
        """Test for _populate_value_from_fuzzydb."""
        assert True

    @pytest.mark.skip("NotImplemented")
    def test_id_lookup(self, sample_files: Path):
        """Test for id_lookup."""
        assert True

    @pytest.mark.skip("NotImplemented")
    def test_populate_datums(self, sample_files: Path):
        """Test for populate_datums."""
        assert True

    @pytest.mark.skip("NotImplemented")
    def test_use_ubi_for_uwi(self, sample_files: Path):
        """Test for use_ubi_for_uwi."""
        assert True
