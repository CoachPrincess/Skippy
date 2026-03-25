Installation
============

This installation guide covers different user types and organisational contexts.
Basic usage of Skippy can be performed using the gswa-skippy project installed from pip and `the skippy expert config available on GitHub. <https://github.com/Geological-Survey-of-Western-Australia/skippy/blob/main/configs/skippy_expert_config.json>`_ .
More advanced usage of Skippy requires cloning the repository and adjusting the Steps in the code.

Basic
-----

Requirements:

* **Python**: 3.12 or higher, with ``pip`` installed.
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
