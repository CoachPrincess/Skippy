Installation
==================

This comprehensive installation guide covers different user types, operating systems, and organisational contexts.

Requirements
-------------

* **Python**: 3.11 or higher
* **Git**: For cloning the repository
* **IDE/text editor**: To modify the Steps or Process, eg. Visual Studio Code
* **Operating System**: Developed and tested on Windows, other OS are presumed functinoal.
* **Database Access**: Access to WAPIMS database or extract (for full functionality). Other databases are configurable.

User Installation
--------------------

**Windows**

.. code-block:: powershell

   # Set execution policy (if needed)
   Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned

   # Create project directory
   mkdir C:\skippy-project
   cd C:\skippy-project

   # Clone repository
   git clone https://github.com/Geological-Survey-of-Western-Australia/skippy.git
   cd skippy

   # Create virtual environment
   py -3.11 -m venv .\.venv

   # Activate environment
   .\.venv\Scripts\activate

   # Install package
   pip install .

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
   pip install .

Developer Installation
-----------------------

For contributors and those modifying the code, follow the user installation steps above first, then install in development mode:

.. code-block:: bash

   # Install package
   pip install -e .

Optional Dependencies
~~~~~~~~~~~~~~~~~~~~~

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

This project uses the Black formatter and Mypy via the Ruff tool.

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
