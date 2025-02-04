from pathlib import Path

import lasio
import lasio.examples
import pytest


def pytest_generate_tests(metafunc):
    """Generate a sample file for each existing las file in tests/mock_files/ ."""
    if "sample_file" in metafunc.fixturenames:
        test_data_dir = Path("tests/mock_files/").absolute()
        assert test_data_dir.exists(), "Sample data not found."

        test_data = list(test_data_dir.glob("*.las"))
        ids = [f.relative_to(test_data_dir).name for f in test_data]

        metafunc.parametrize("sample_file", test_data, ids=ids)


def test_get_curve_alias(sample_file):
    """Check if file can be read with lasio."""
    las = lasio.LASFile(sample_file)
    assert "DEPT" in las.curves
