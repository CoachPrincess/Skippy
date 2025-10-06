Quickstart Guide
==================

This comprehensive installation guide covers different user types, operating systems, and organizational contexts.

Requirements
-------------

* **Python**: 3.11 or higher (required)
* **Git**: For cloning the repository
* **IDE/text editor**: Desired IDE/text editor, eg. Visual Studio Code
* **Operating System**: Windows 10/11, macOS 10.15+, or Linux (Ubuntu 18.04+)
* **Database Access**: ccess to WAPIMS database (for full functionality)

.. note::
   
   Recommended VS Code extensions:
    - Python
    - Gitlens
    - Ruff


User Installation
--------------------

GSWA Users
~~~~~~~~~~

GSWA users have special installation procedures and paths.

**Windows (GSWA Standard)**

.. code-block:: powershell

   # Set execution policy (if needed)
   Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned

   # Navigate to GSWA workspace
   cd C:\workplace\projects

   # Clone repository
   git clone https://github.com/Geological-Survey-of-Western-Australia/skippy.git
   cd skippy

   # Create virtual environment in designated GSWA location
   py -3.11 -m venv C:\workplace\environment\.virtualenvs\skippy

   # Activate environment
   C:\workplace\environment\.virtualenvs\skippy\Scripts\activate

   # Install package
   pip install .


Non GSWA External Users
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

**Windows (External Users)**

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

**macOS (External Users)**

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


**Linux (External Users)**

.. code-block:: bash

   # Update package manager (Ubuntu/Debian)
   sudo apt update
   sudo apt install python3.11 python3.11-venv git

   # Or for RedHat/CentOS
   # sudo yum install python3.11 python3.11-venv git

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
   pip install .[internal] # GSWA internal tools

   # macOS/Linux (use quotes)
   pip install '.[dev]'
   pip install '.[docs]'
   pip install '.[tests]'
   pip install '.[internal]'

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

Use Ruff for linting and formatting with Google docstring conventions:

.. code-block:: bash

   # Check code style and lint
   ruff check

   # Auto-format code
   ruff format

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
