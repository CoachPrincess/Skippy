"""Pytest configuration and fixtures for unit tests.

This module provides common fixtures and configuration for Skippy unit tests,
including test data setup and shared utilities.
"""

import json
from pathlib import Path

import lasio
import pytest


def pytest_generate_tests(metafunc) -> None:
    """Parametrize tests with all LAS files from mock_files directory.

    This hook automatically discovers all .las files in the tests/mock_files/
    directory and parametrizes tests that use the 'sample_files' fixture,
    running the test once for each discovered LAS file.

    Args:
        metafunc: Pytest metafunc object for test parametrization.
    """
    if "sample_files" in metafunc.fixturenames:
        test_data_dir = Path("tests/mock_files/").absolute()
        assert test_data_dir.exists(), "Sample data not found."

        test_data = list(test_data_dir.glob("*.las"))
        ids = [f.relative_to(test_data_dir).name for f in test_data]

        metafunc.parametrize("sample_files", test_data, ids=ids)


@pytest.fixture
def lasfile() -> lasio.LASFile:
    """Provide a loaded LAS file for testing.

    Loads the first .las file found in the tests/mock_files/ directory
    using lasio's normal parsing engine. This fixture is used for tests
    that require a single LAS file object.

    Yields:
        lasio.LASFile: Loaded LAS file object ready for testing.

    Raises:
        AssertionError: If the mock_files directory doesn't exist.
    """
    test_data_dir = Path("tests/mock_files/").absolute()
    assert test_data_dir.exists(), "Sample data not found."
    las_path = next(test_data_dir.glob("*.las"))

    yield lasio.LASFile(las_path, engine="normal")


@pytest.fixture
def config() -> dict:
    """Provide expert configuration dictionary for testing.

    Loads the expert configuration from configs/skippy_expert_config.json
    which contains curve aliases, parameter mappings, and other processing
    rules used by Skippy's harmonisation steps.

    Returns:
        dict: Expert configuration dictionary containing processing rules.

    Raises:
        AssertionError: If the expert config file doesn't exist.
    """
    config_path = Path("configs/skippy_expert_config.json")
    assert config_path.absolute().exists(), (
        f"Expert config not found in {config_path.absolute()}"
    )

    return json.loads(config_path.read_text())
