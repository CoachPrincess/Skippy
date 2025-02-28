from types import SimpleNamespace
import lasio
import pytest

import cygnet_skippy.processing_steps.las_formatting as las_formatting


class TestRun:
    """Test run step of las_formatting."""

    @pytest.mark.skip("Not implemented")
    def test_read_las(lasfile):
        """Check if las file can be read with lasio.

        las_formatting is a very simple module, where the only code to test is
        lasio.read(). This is assumed to work already, and is performed as part of
        the lasfile fixture. We simply assert that the fixture runs here.
        """
        assert lasfile
