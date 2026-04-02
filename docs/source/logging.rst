Logging
-------
Skippy's logging system follows the principle of the `gswa-atratus logging system <https://gswa-atratus.readthedocs.io/en/latest/logging_exceptions/>`_.
This logging system is intended to generate reports that help identify and prioritise code and data issues.
These logs and exceptions are split into those relevant to the SME, and those addressable by the developer/maintainers.
For example in Skippy, if files are failing due to an unknown mnemonic, the SME can focus on defining it within the SME config.

To initialise this logging system, call ``atratus.use_gdt_logging()`` near the top of the script, shown in the logging section of :doc:`workflow`. 
Skippy also includes a custom exception hook which will log errors that cause the application to quit unexpectedly.

When a Process fails, consult the logs in the configured ``output_dir``:

1. Check ``gdt.log`` for program errors, and indication that issues are present in the KnownException log.

.. code-block::

    2025-01-01 12:00:00,000: gswa_skippy:84 | INFO | "Empress 1 & 1A.las" failed during: Step_1_HarmoniseParams. Check Known Exceptions log file.

2. Check ``KnownExceptions.log`` for detailed error information addressable by the SME. 

.. code-block::

   2025-01-01 12:00:00,000: gswa_skippy."Empress 1 & 1A".Process.HarmoniseParams:463 | INFO | KnownException: -> ValueError("could not convert string to float: '1a'")

Structured Logging
~~~~~~~~~~~~~~~~~~
Skippy aims to provide output logs that can be filtered and queried for better understanding and triage.
In addition to commonly logged context, Skippy includes the Process, Step, and filename being processed.

.. code-block:: python

   # Standard pattern used in all steps
   self.logger.warning(
       "KnownException:",
       exc_info=True,
       extra={
           "process_": "Skippy",
           "step_": type(self).__name__,
           "input_": self.global_cfg["input_"].name,
       }
   )

The ``extra`` dictionary provides structured context that can be filtered and analyzed:

- ``process_``: Always "Skippy" (identifies the Process)
- ``step_``: Step class name (e.g., "HarmoniseParams", "DeSurvey")
- ``input_``: Original LAS filename being processed

.. note::
    Logging in the parent package ``gswa_atratus`` is under review to improve the structure and interpretability of the logs.
    
    The logging implementation in Skippy is also under review, specifically where logging and exceptions are handled.

You may start to see SmeIssue, DevIssue, or even MnemonicIssue throughout the codebase and logs. 
These are initial attempts to capture Python Exceptions, redirect and translate them to actionable items with a geoscience explanation.