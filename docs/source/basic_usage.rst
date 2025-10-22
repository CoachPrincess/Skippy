Basic Usage
===========

This guide covers the fundamental usage patterns for Skippy's petrophysical data harmonisation.

Quick Start
-----------

The primary starting point for Skippy is the ``__main__.py`` script.
Several main user options exist:

    - ``data_path`` - Location of your extracted input LAS files.
    - ``output_dir`` - Where to save resulting harmonised LAS files and logs.
    - ``sme_config_path`` **(important!)** - Location of the SME configuration JSON file. See :ref:`sme_config` for details.   
    - ``params_cfg_path`` `(optional)` - `geo-digital-tools` style SQL query JSON for database used to populate metadata fields.
    - ``desurvey_cfg_path`` `(optional)` - `geo-digital-tools` style SQL query JSON for database used for Desurvey calculation.

Once these options have been set, process LAS files through the steps by running the script.

   .. code-block:: bash

      python __main__.py

Continue reading about the Skippy workflow and ``__main__.py`` script in :doc:`workflow`.

.. tip::
   The ``__main__.py`` script and ``configs/`` in https://github.com/Geological-Survey-of-Western-Australia/Skippy/tree/v1.0.0 reflect the configuration used for the Skippy data release.
