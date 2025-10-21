Installation
============

This installation guide covers different user types and organisational contexts.
Basic usage of Skippy can be performed entirely with the gswa-skippy project installed from pip and the SME config available on GitHub.
More advanced usage of Skippy requires cloning the repository and adjusting the Steps in the code.

Basic
-----

Requirements:

* **Python**: 3.11 or higher, with ``pip`` installed.
* **Operating System**: Developed and tested on Windows, other OS are presumed functional.

**Windows**

.. code-block:: powershell

   # Set execution policy in Powershell (if needed)
   Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned

   # Create virtual environment
   python -m venv .venv_skippy

   # Activate environment
   .venv_skippy\Scripts\activate

   # Install skippy from pypi
   pip install gswa_skippy

Advanced
--------

If you want to adjust the Skippy code for your use case, clone the Skippy repository at https://github.com/Geological-Survey-of-Western-Australia/skippy.
If you do, please contribute back to skippy! See :doc:`contributing`.

Requirements:

* **Git**: For cloning the repository.
* **IDE/text editor**: To modify the Steps or Process, eg. Visual Studio Code.
* **Database Access**: Access to WAPIMS database or extract (for full functionality). Other databases are configurable.

**Windows**

.. code-block:: powershell

   # Clone repository
   git clone https://github.com/Geological-Survey-of-Western-Australia/skippy.git
   cd skippy

   # Create virtual environment
   python -m venv .venv_skippy

   # Activate environment
   .venv_skippy\Scripts\activate

   # Install the local copy of skippy, in editable mode
   pip install -e pyproject.toml



**macOS**

.. code-block:: bash

   # Create project directory
   mkdir -p ~/projects/skippy-project
   cd ~/projects/skippy-project

   # Clone repository
   git clone https://github.com/Geological-Survey-of-Western-Australia/skippy.git
   cd skippy

   # Create virtual environment
   python3.11 -m venv ./.venv

   # Activate environment
   source ./.venv/bin/activate

   # Install package
   pip install -e .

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
~~~~~~~~~~~~~~~~~~~~~~~

.. code-block:: shell

   # Clean old API documentation
   rm -rf docs/source/api

   # Generate API documentation from source code
   sphinx-apidoc -o docs/source/api src --no-toc

   # Clean previous build
   rm -rf docs/build

   # Build with live reload (auto-rebuild on changes)
   sphinx-autobuild docs/source docs/build/html

Next Steps
----------

* :doc:`basic_usage` - Configure expert rules and database connections
