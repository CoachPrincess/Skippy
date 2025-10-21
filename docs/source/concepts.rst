Additional information
======================

1. :ref:`validation`
2. :ref:`Extending`
3. :ref:`parallel`

.. _validation:

Step Validation
---------------
Steps perform a series of checks prior to running, to validate if the configuration and input LAS file are valid for the Step.
These are performed within the ``Step.canhandle()`` method.
Data or configs that do not conform to the checks will cause that Step to fail, and the cause will be logged in the KnownException log.

.. _Extending:

Extending Skippy
----------------

Skippy is currently used to clean large volumes of LAS *metadata*, for integration of many wells in large scale studies.
No *data* validation steps are included, but these could be added to the pipeline.
For example, checking for anomalous values and missing values.
To do this, define a new ``Step`` subclass and include it at the end of the ``Process`` in ``__main__.py``.

Adding a new Step is detailed in :doc:`custom_steps`.

.. _parallel:

Parallel Processing
-------------------
Each LAS file is independently processed. 
This enables parallel processing, controlled through variables in the ``__main__.py`` script.
The considerations for number of threads to use are (in order):

    1. Max simultaneous connections to query values from the SQL database.
    2. Available cpu cores.
    3. Disk write speed for output directory.
    4. Disk read speed for input directory.

.. warning:: Parallel processing is in an experimental state. It has not been thoroughly tested.
