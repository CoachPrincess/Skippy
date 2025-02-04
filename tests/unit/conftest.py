import json
from pathlib import Path

import lasio
import pytest


def pytest_generate_tests(metafunc):
    """Generate a sample file for each existing las file in tests/mock_files/ ."""
    if "sample_files" in metafunc.fixturenames:
        test_data_dir = Path("tests/mock_files/").absolute()
        assert test_data_dir.exists(), "Sample data not found."

        test_data = list(test_data_dir.glob("*.las"))
        ids = [f.relative_to(test_data_dir).name for f in test_data]

        metafunc.parametrize("sample_files", test_data, ids=ids)


@pytest.fixture
def lasfile():
    """Load the first LAS file found in tests/mock_files/ ."""
    test_data_dir = Path("tests/mock_files/").absolute()
    assert test_data_dir.exists(), "Sample data not found."
    las_path = next(test_data_dir.glob("*.las"))

    yield lasio.LASFile(las_path, engine="normal")

@pytest.fixture
def config():
    """Load the expert config from configs/skippy_expert_config.json."""
    config_path = Path("configs/skippy_expert_config.json")
    assert config_path.absolute().exists(), f"Expert config not found in {config_path.absolute()}"

    return json.loads(config_path.read_text())
    