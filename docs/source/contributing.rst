.. include:: ../../CONTRIBUTING.md
   :parser: myst_parser.sphinx_


Developer Installation
----------------------
Install optional dependency groups as needed:

.. code-block:: bash

   # Windows
   pip install .[dev]      # Development tools
   pip install .[docs]     # Documentation building
   pip install .[tests]    # Testing only

   # macOS/Linux (use quotes)
   pip install '.[dev]'
   pip install '.[docs]'
   pip install '.[tests]'

Testing
~~~~~~~
This project uses the pytest framework for testing and pytest-cov for coverage reporting. Tests can be run via command line or VSCode testing panel.

.. code-block:: shell

   # Run all tests
   pytest

   # Run tests in specific directory
   pytest tests/unit/

   # Run with coverage
   pytest --cov=cygnet_skippy

   # Run with coverage report
   pytest --cov=cygnet_skippy --cov-report=html

   # Generate XML coverage report (for CI/CD)
   pytest --cov=cygnet_skippy --cov-report=xml:tests/coverage.xml


Code Quality
~~~~~~~~~~~~
This project uses Mypy and the Black formatter via the Ruff tool.

Building Documentation
~~~~~~~~~~~~~~~~~~~~~~

.. code-block:: shell

   # Clean old API documentation
   rm -rf docs/source/api

   # Generate API documentation from source code
   sphinx-apidoc -o docs/source/api src --no-toc

   # Clean previous build
   rm -rf docs/build

   # Build with live reload (auto-rebuild on changes)
   sphinx-autobuild docs/source docs/build/html
