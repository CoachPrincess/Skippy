Troubleshooting
===============

This guide helps diagnose and resolve common issues when using Skippy. Most operational problems surface in log output, so the sections below focus on reading logs, interpreting `KnownException` entries, and addressing recurring data or configuration issues.

**Quick Find**: Use Ctrl+F (Cmd+F on Mac) or your browser's search to jump straight to relevant keywords:

- **Error messages**: KeyError, ValueError, NotImplementedError
- **Step names**: Step_0_File_Validation, Step_5_Desurvey, etc.
- **Specific issues**: "missing curves", "coordinate", "memory", "performance"

.. contents:: **Table of Contents**
   :local:
   :depth: 3

----

Top 5 Common Issues & Quick Fixes
----------------------------------

Start here if you're encountering one of these frequent problems:

1. **"Fuzzy logic is hard" error** → :ref:`fuzzy-logic-error`

   - **Cause**: Multiple database wells match with the same fuzzy score
   - **Quick fix**: Check ``KnownExceptions.log``, identify the well name, correct it in your LAS file header

2. **"['GR'] not in index"** → :ref:`missing-required-curves`

   - **Cause**: Step 6 requires GR, X_LOC, Y_LOC, Z_LOC curves and UWI well parameter
   - **Quick fix**: Check if GR curve exists or if Step 5 (DeSurvey) was skipped

3. **"DeSurvey failed check [...'UWI': False...]"** → :ref:`desurvey-preflight-checks`

   - **Cause**: Missing survey data in WAPIMS database for this well
   - **Quick fix**: Verify UWI is correct, or skip Step 5 if survey data unavailable

4. **"Station files not supported"** → :ref:`station-files-error`

   - **Cause**: LAS file contains station (stationary) logs, not depth-indexed logs
   - **Quick fix**: Filter out station files before processing

5. **Slow processing / Memory issues** → :ref:`performance-issues`

   - **Cause**: Too many intermediate saves or large batch processing
   - **Quick fix**: Set ``save=False`` on Steps 0-5, process files individually

.. tip::
   For comprehensive debugging workflow, see :ref:`log-triage-workflow` below. For pipeline setup details, refer to :doc:`basic_usage`.

----

Essential References
--------------------

For a walkthrough of the processing pipeline and code snippets that set up each `Step`, see :doc:`basic_usage`. The quick-start guide already covers:

- Full pipeline breakdown (Steps 0-6) and their responsibilities
- Example `cygnet.Process` setup showing how to inspect ``step_history``
- Guidance on enabling or disabling intermediate saves (`save=True`)

Treat this troubleshooting chapter as a companion when something fails or behaviour differs from expectations.

.. _log-triage-workflow:

Log-Based Triage Workflow
-------------------------

.. _check-logs:

First Steps: Check Logs
^^^^^^^^^^^^^^^^^^^^^^^^

When processing fails, follow this sequence:

1. **Check gdt.log for pipeline overview**:

   .. code-block:: bash

      grep "failed" outputs/gdt.log

   Shows which LAS file failed and at which step.

2. **Check KnownExceptions.log for error details**:

   .. code-block:: bash

      tail -50 outputs/KnownExceptions.log

   Contains detailed exception information.

3. **Check step history** (in your processing code):

   .. code-block:: python

      history = list(skippy_process.step_history)
      print(f"Stopped at: {history[-1] if history else 'before any step ran'}")

   .. note::
      See :doc:`basic_usage` for complete ``step_history`` inspection examples.

.. _enable-intermediate-outputs:

Enable Intermediate Outputs
^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Enable ``save=True`` on each step (see :doc:`basic_usage`). Skippy saves to subdirectories like ``outputs/Step_0_File_Validation/``, with spaces in filenames replaced by underscores (``My Well.las`` → ``My_Well.las``).

.. code-block:: python

   import lasio

   # Compare step outputs
   step_0 = lasio.read("outputs/Step_0_File_Validation/example.las")
   step_1 = lasio.read("outputs/Step_1_HarmoniseParams/example.las")

   # Find what changed
   added = set(step_1.curves.keys()) - set(step_0.curves.keys())
   print(f"Added in Step 1: {added}")

.. note::
   Step 4 (ConvertUnits) and Step 6 (WritetoDatabase) don't write intermediate LAS files, even with ``save=True``.

Common Issues
-------------

Quick Reference Table
^^^^^^^^^^^^^^^^^^^^^

Common error messages and their solutions. Click section links for detailed troubleshooting.

.. list-table::
   :widths: 35 25 40
   :header-rows: 1

   * - Error Message
     - Failed Step
     - Solution (click for details)
   * - ``NotImplementedError('Fuzzy logic is hard.')``
     - Step 1
     - :ref:`fuzzy-logic-error` - Multiple database wells match
   * - ``Station files not supported``
     - Step 0
     - :ref:`station-files-error` - Filter station logs before processing
   * - ``DeSurvey failed check [...UWI': False...]``
     - Step 5
     - :ref:`desurvey-preflight-checks` - Survey data missing for this well
   * - ``KeyError("['GR'] not in index")``
     - Step 6
     - :ref:`missing-required-curves` - GR curve missing (or X_LOC/Y_LOC/Z_LOC)
   * - ``ValueError('azi cannot contain nan values')``
     - Step 5
     - :ref:`desurvey-preflight-checks` - NaN values in survey data
   * - ``KeyError('No ~ sections found')``
     - Step 0
     - :ref:`las-parsing-errors` - Invalid or corrupted LAS file
   * - ``ConvertUnits missing LATI/LONG``
     - Step 4
     - :ref:`coordinate-conversion` - Add coordinates to LAS file
   * - Slow processing / High memory
     - All steps
     - :ref:`performance-issues` - Disable intermediate saves, reduce batch size

**By Processing Step**:

- **Step 0** (SafeReadLas): :ref:`las-parsing-errors`, :ref:`station-files-error`
- **Step 1** (HarmoniseParams): :ref:`fuzzy-logic-error`, :ref:`database-connection`
- **Step 2** (HarmoniseCurves): :ref:`configuration-issues`
- **Step 3** (MergeCurves): :ref:`configuration-issues`
- **Step 4** (ConvertUnits): :ref:`coordinate-conversion`
- **Step 5** (DeSurvey): :ref:`desurvey-preflight-checks`, :ref:`database-connection`
- **Step 6** (WritetoDatabase): :ref:`missing-required-curves`

----

Detailed Troubleshooting
^^^^^^^^^^^^^^^^^^^^^^^^^

.. _fuzzy-logic-error:

Known Exception: Fuzzy Logic Not Implemented
""""""""""""""""""""""""""""""""""""""""""""

``HarmoniseParams`` raises this when multiple database wells share the same fuzzy match score **and** the same well number. Inside ``fuzzymatch_db()``, Skippy aborts when more than one matching row survives the numeric tie-breaker.

**Diagnosis**:

Check ``KnownExceptions.log`` for the well name that failed. Then inspect the WAPIMS database to identify wells with similar names:

.. code-block:: python

   import pandas as pd

   # Find wells with similar names in the database
   well_name = "problematic_well_name"  # From KnownExceptions.log
   similar = params_df[params_df["WELL"].str.contains("pattern", case=False)]
   print(similar[["WELL"]])

For detailed fuzzy matching logic, see ``harmonise_params.py:320-389``.

**Solutions**:

1. **Improve LAS well identification**: Update the ``WELL`` header in the LAS file to include distinguishing information (e.g., run number, sidetrack designation) so fuzzy matching becomes unique.

2. **Refine database records**: If the database contains duplicate entries for the same well, clean the database to ensure unique well identifiers.

3. **Extend fuzzy matching logic**: Modify ``fuzzymatch_db()`` to implement tie-breaking based on additional criteria (e.g., date, location, operator).

.. _station-files-error:

Known Exception: Station Files Not Supported
""""""""""""""""""""""""""""""""""""""""""""

``SafeReadLas`` intentionally rejects station logs (depth-independent LAS files) because Skippy's processing pipeline is designed for depth-indexed logging data. The check is performed in ``las_formatting.py`` by examining the input filename for the word "station".

**Prevention**:

Filter station files before processing:

.. code-block:: python

   from pathlib import Path

   input_dir = Path("path/to/las/files")
   las_files = [
       f for f in input_dir.glob("*.las")
       if "station" not in f.name.lower()
   ]

**Alternative handling**:

If you need to process station data, use alternative tooling that supports depth-independent LAS content. Station logs require different processing logic than depth-based well logs.

.. _desurvey-preflight-checks:

Known Exception: DeSurvey Preflight Checks
""""""""""""""""""""""""""""""""""""""""""

``DeSurvey`` validates prerequisites before running wellpathpy calculations. The step performs four checks in the ``canhandle()`` method (see ``desurvey.py:152-157``). A failure entry looks like:

.. code-block::

   KnownException: DeSurvey failed check [{'Input is valid': True, 'LASFile has UWI': True, 
   'Survey data loaded': True, 'Survey database contains current borehole UWI': False}]

**The four validation checks:**

1. **Input is valid**: Confirms input is a valid ``lasio.LASFile`` object
2. **LASFile has UWI**: Checks that the LAS file has a non-empty UWI parameter
3. **Survey data loaded**: Verifies ``survey_df`` is a valid pandas DataFrame in ``global_cfg``
4. **Survey database contains current borehole UWI**: Confirms the ``survey_df`` contains rows where ``BoreholeId`` matches the LAS file's UWI

**Troubleshooting**:

The check dictionary in the error message shows which validation failed. See :ref:`check-logs` for how to view error details.

- If **"LASFile has UWI": False**: The LAS file is missing a UWI parameter or it's empty. Add or correct the ``UWI`` in the ``~Well`` section.

- If **"Survey data loaded": False**: No ``survey_df`` was provided when creating the ``Process``. Ensure you pass ``survey_df=desurvey_df`` to ``cygnet.Process()``. See :doc:`basic_usage` for setup examples.

- If **"Survey database contains current borehole UWI": False**: The ``survey_df`` doesn't contain deviation data for this well's UWI. Check that:

  1. The LAS ``UWI`` exactly matches a ``BoreholeId`` in your survey DataFrame
  2. Survey data was successfully loaded from WAPIMS (see :ref:`database-connection`)
  3. The well actually has deviation survey data available

**Solutions**:

1. **Verify UWI matching**:

   .. code-block:: python

      import lasio

      las = lasio.read("problematic_file.las")
      print(f"LAS UWI: '{las.well.UWI.value}'")

      # Check if this UWI exists in survey data
      matching_surveys = survey_df[survey_df["BoreholeId"] == las.well.UWI.value]
      print(f"Survey records found: {len(matching_surveys)}")
      if len(matching_surveys) == 0:
          print(f"Available BoreholeIds: {survey_df['BoreholeId'].unique()[:10]}")

2. **Skip DeSurvey when survey data unavailable**: Remove the DeSurvey step from your processing pipeline, or only add it conditionally when survey data exists.

3. **Provide minimal survey nodes**: If you have partial survey data, ensure it includes at minimum MD (measured depth), Inclination, and Azimuth columns for wellpathpy to interpolate the well path.

.. _database-connection:

Database Connection Issues
""""""""""""""""""""""""""

**Symptoms**:
- Processing fails at Step 1 (HarmoniseParams) or Step 5 (DeSurvey)
- Log shows connection errors or "Could not connect to databases"
- No WAPIMS data available

**Diagnosis**:

.. code-block:: python

   from cygnet_skippy.steps.common import load_wapims_data
   from pathlib import Path

   params_df, survey_df = load_wapims_data(
       Path("configs/gdt_wapims_view_wells.json"),
       Path("configs/gdt_wapims_survey.json")
   )

   if params_df is None or survey_df is None:
       print("✗ Database connection failed")
   else:
       print(f"✓ Loaded {len(params_df)} params, {len(survey_df)} surveys")

**Solutions**:

1. **Verify configuration files exist**: ``ls configs/gdt_wapims_*.json``

2. **Check database credentials** (GSWA internal users only)

3. **External users**: Provide pre-processed DataFrames or skip database-dependent steps

.. _missing-required-curves:

Missing Required Curves for Database Writing
""""""""""""""""""""""""""""""""""""""""""""

**Symptoms**:
- ``KeyError: "['GR'] not in index"``
- ``KeyError: "['X_LOC'] not in index"`` (or Y_LOC, Z_LOC)
- Processing fails at **Step 6: WritetoDatabase**

**Cause**:

``WritetoDatabase`` (see ``database_write.py:81``) requires these curves:

1. ``GR`` - Gamma Ray
2. ``X_LOC``, ``Y_LOC``, ``Z_LOC`` - Spatial coordinates (easting, northing, elevation)

Plus the ``UWI`` well parameter (added automatically from LAS header).

**Diagnosis**:

Check Step 5 output for required curves:

.. code-block:: python

   import lasio

   las = lasio.read("outputs/Step_5_Desurvey/your_file.las")
   required = ["GR", "X_LOC", "Y_LOC", "Z_LOC"]
   missing = [c for c in required if c not in las.curves.keys()]
   print(f"Missing: {missing}" if missing else "✓ All required curves present")

**Solutions**:

1. **If GR is missing**: The input file doesn't have a gamma ray curve, or uses a non-standard mnemonic. Add custom aliases to ``Sections.Curve_alias.GR`` in ``configs/skippy_expert_config.json`` (already includes 150+ aliases).

2. **If X_LOC/Y_LOC/Z_LOC are missing**: These are created by Step 5 (DeSurvey). Check if Step 5 was skipped or failed:

   - See :ref:`check-logs` to verify Step 5 executed
   - See :ref:`desurvey-preflight-checks` for common DeSurvey failures
   - Verify survey data availability (:ref:`database-connection`)

3. **Skip WritetoDatabase step**: If you only need harmonised LAS files, remove Step 6 from your pipeline.

4. **Filter files before processing**: Pre-filter files without GR curves to avoid failures at Step 6.

.. _las-parsing-errors:

LAS File Parsing Errors
"""""""""""""""""""""""

**Symptoms**:
- ``KnownException: Input filepath is not a .las file``
- ``KnownException: -> KeyError('No ~ sections found. Is this a LAS file?')``
- ``KnownException: -> ValueError(...)`` or other lasio parsing exceptions
- Processing fails at **Step 0: SafeReadLas**

**Cause**:

``SafeReadLas`` uses lasio to read LAS files (see ``las_formatting.py:124``).
Common issues include:

- File doesn't have a ``.las`` extension
- Missing or malformed LAS section headers (``~Version``, ``~Well``, ``~Curve``, etc.)
- Invalid file encoding (not ASCII/UTF-8 compatible)
- Corrupted file structure or binary data

**Diagnosis**:

Test if lasio can read the file:

.. code-block:: python

   import lasio

   try:
       las = lasio.read("problematic_file.las")
       print(f"✓ Read {len(las.curves)} curves")
   except Exception as e:
       print(f"✗ {type(e).__name__}: {e}")

**Solutions**:

1. **Verify file extension**: Ensure file has ``.las`` extension (case-insensitive)

2. **Check LAS structure**: Valid LAS files must contain section headers (``~Version``, ``~Well``, ``~Curve``, ``~A``). Use ``head -50 file.las | grep "^~"`` to verify.

3. **Verify file encoding**: Use ``file problematic_file.las`` to check it's ASCII/UTF-8 text, not binary data.

4. **Try different encoding** (if text encoding is the issue):

   .. code-block:: python

      import lasio

      for encoding in ['ascii', 'utf-8', 'latin-1', 'cp1252']:
          try:
              las = lasio.read("file.las", encoding=encoding)
              print(f"✓ Success with {encoding}")
              break
          except:
              continue

5. **Filter incompatible files**: If a file consistently fails, exclude it before processing. Skippy is designed for LAS 2.0 standard files.

.. _configuration-issues:

Configuration Issues
""""""""""""""""""""

**Symptoms**:
- ``KnownException: -> KeyError('Sections')`` (or other top-level keys)
- ``KnownException: -> KeyError('Curve_alias')`` (missing nested configuration)
- Processing fails at **Step 2 (HarmoniseCurves)** or **Step 3 (MergeCurves)**
- Curves are not being harmonised to expected mnemonics

**Cause**:

The expert configuration file (``configs/skippy_expert_config.json``) defines how Skippy harmonises curve names, parameter names, units, and descriptions. Steps access this via dictionary lookups (e.g., ``config["Sections"]["Curve_alias"]`` in ``harmonise_curves.py:119``). Missing keys or malformed JSON will cause KeyError exceptions.

**Diagnosis**:

Validate the configuration file:

.. code-block:: bash

   # Check JSON syntax
   python -m json.tool configs/skippy_expert_config.json > /dev/null

**Solutions**:

1. **Restore from version control** if configuration is corrupted:

   .. code-block:: bash

      git checkout configs/skippy_expert_config.json

2. **Add missing curve or parameter aliases**: Edit ``configs/skippy_expert_config.json`` to add custom aliases to ``Sections.Curve_alias`` or ``Param_alias``. After editing, validate JSON syntax (see Diagnosis above).

3. **Verify configuration structure**: The config must include top-level keys: ``metric_distance``, ``Sections``, ``Param_alias``, ``Units``, ``Descriptions``. See :doc:`configuration` for detailed structure documentation.

4. **Test incrementally**: After modifying the configuration, test with a single file before batch processing.

.. _coordinate-conversion:

Coordinate Conversion Issues (Step 4: ConvertUnits)
"""""""""""""""""""""""""""""""""""""""""""""""""""

.. important::
   Despite its name, ``ConvertUnits`` does **NOT** convert curve units. It only performs **coordinate conversion** from lat/lon to UTM (XCOORD/YCOORD). See [convert_units.py:29-47](src/cygnet_skippy/steps/convert_units.py#L29).

**Symptoms**:
- XCOORD/YCOORD coordinates are incorrect or missing
- Processing fails at **Step 4: ConvertUnits**
- Warning: "ConvertUnits missing LATI/LONG for file ..."

**What Step 4 Does**:

1. Normalizes latitude/longitude precision to 6 decimal places
2. Calculates UTM coordinates from LATI/LONG and populates XCOORD/YCOORD
3. Uses WGS84 datum (NOT GDA94/MGA94)

**Diagnosis**:

Check if LATI/LONG parameters exist:

.. code-block:: python

   import lasio

   las = lasio.read("input_file.las")
   if "LATI" in las.well and "LONG" in las.well:
       print(f"✓ Lat: {las.well.LATI.value}, Lon: {las.well.LONG.value}")
   else:
       print("✗ Missing LATI/LONG parameters")

**Solutions**:

1. **If LATI/LONG are missing**: ConvertUnits will be skipped. Add coordinates manually, extract from WAPIMS during Step 1, or skip Step 4 if not needed.

2. **If XCOORD/YCOORD values are incorrect**: Verify LATI/LONG accuracy. Check UTM zone (Western Australia: zones 49-52 South).

3. **If you need GDA94/MGA94 coordinates**: Skippy uses WGS84. The difference is typically <1 meter. For precise GDA94 coordinates, use external tools like pyproj for datum transformation, or pre-populate XCOORD/YCOORD and skip Step 4.

**Note**: Skippy does not convert **curve units** (e.g., feet to meters). Curve units are preserved as-is from the input LAS after harmonisation.

.. _performance-issues:

Memory and Performance Issues
"""""""""""""""""""""""""""""

**Symptoms**:
- Slow processing (taking hours for hundreds of files)
- High memory usage (>8GB for large batches)
- System becomes unresponsive during processing
- Out-of-memory errors or crashes

**Understanding Performance**:

Skippy's performance is affected by:

1. **File I/O**: Each step with ``save=True`` writes intermediate LAS files to disk
2. **Database queries**: WAPIMS lookups in Step 1 (HarmoniseParams) and Step 5 (DeSurvey)
3. **File size**: Larger LAS files (more curves, longer depth ranges) take longer
4. **Number of files**: Processing scales linearly with file count

**Solutions**:

1. **Disable intermediate saves** (improves performance by 30-50%): Set ``save=False`` on Steps 0-4, only save Step 5 output. See :doc:`basic_usage`.

2. **Optimize database connections**: Load DataFrames once at startup and reuse them (see :doc:`basic_usage`).

3. **Filter files before processing**: Exclude large files (>50MB) or problematic files (station logs) before processing.

4. **Process in batches**: For very large datasets (thousands of files), process in smaller batches to manage memory.

.. _log-analysis:

Log Analysis
------------

Understanding Log Files
^^^^^^^^^^^^^^^^^^^^^^^

Skippy writes two main log files to the ``output_dir`` specified when creating the ``cygnet.Process`` instance:

1. **gdt.log** - High-level processing summary showing which files succeeded or failed
2. **KnownExceptions.log** - Detailed exception information for failed files

**Log Format Examples**:

.. code-block:: text

   # gdt.log format:
   2025-07-15 19:10:25,616: cygnet_skippy:90 | INFO | "filename.las" completed without error.
   2025-07-15 19:10:25,867: cygnet_skippy:84 | INFO | "filename.las" failed during: Step_6_DB_Load. Check Known Exceptions log file.

   # KnownExceptions.log format:
   2025-07-15 19:10:25,867: cygnet_skippy."filename".Process.WritetoDatabase:49 | INFO | KnownException: -> KeyError("['GR'] not in index")

Note: Despite being failures, exceptions are logged at **INFO** level (not ERROR) in KnownExceptions.log. This is intentional - they are "known" exceptions that are expected to occur during batch processing.

.. _analyze-logs:

Analyze Processing Results
^^^^^^^^^^^^^^^^^^^^^^^^^^

**Quick summary**:

.. code-block:: bash

   # Count successful and failed files
   grep "completed without error" outputs/gdt.log | wc -l
   grep "failed during" outputs/gdt.log | wc -l

   # Show failure summary by step
   grep "failed during" outputs/gdt.log | cut -d':' -f2 | sort | uniq -c | sort -rn

**Detailed analysis**:

For comprehensive log analysis, use this Python script:

.. code-block:: python

   from pathlib import Path
   from collections import Counter
   import re

   gdt_log = Path("outputs/gdt.log")

   # Count successes and failures
   lines = gdt_log.read_text().splitlines()
   successes = [l for l in lines if "completed without error" in l]
   failures = [l for l in lines if "failed during" in l]

   print(f"Success: {len(successes)}, Failed: {len(failures)}")

   # Failures by step
   step_failures = Counter()
   for line in failures:
       match = re.search(r'failed during: (Step_\d+_\w+)', line)
       if match:
           step_failures[match.group(1)] += 1

   for step, count in step_failures.most_common():
       print(f"  {step}: {count} files")

See :ref:`check-logs` for log file locations.

Find Failed Files
^^^^^^^^^^^^^^^^^

**Quick extraction**:

.. code-block:: bash

   # List failed files
   grep "failed during" outputs/gdt.log | cut -d'"' -f2

   # Failed files with step info
   grep "failed during" outputs/gdt.log | sed 's/.*"\(.*\)" failed during: \(.*\)\. Check.*/\1 - \2/'

**Group by step** (Python):

.. code-block:: python

   import re
   from pathlib import Path
   from collections import defaultdict

   gdt_log = Path("outputs/gdt.log")
   pattern = r'"([^"]+)" failed during: (Step_\d+_\w+)'
   matches = re.findall(pattern, gdt_log.read_text())

   failures_by_step = defaultdict(list)
   for filename, step in matches:
       failures_by_step[step].append(filename)

   for step, files in sorted(failures_by_step.items()):
       print(f"{step}: {len(files)} files")

Investigate Specific Failures
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

**Find exceptions for a specific file**:

.. code-block:: bash

   grep "filename.las" outputs/KnownExceptions.log

Getting Help
------------

Support Channels
^^^^^^^^^^^^^^^^

**For GSWA Internal Users**:

- Contact the Geoscience Data Integrations (GDI) Team
- Email: gdi.contact@demirs.wa.gov.au

**For External Users and Contributors**:

- GitHub Issues: https://github.com/GeologicalSurveyOfWesternAustralia/skippy 
- Check the GitHub repository for contribution guidelines and issue templates

When Reporting Issues
^^^^^^^^^^^^^^^^^^^^^

To help diagnose issues quickly, include:

1. **Error Details**: Complete error messages from logs (see :ref:`check-logs`), failed step name, number of affected files
2. **Environment Information**: Run the diagnostic script at :ref:`collect-diagnostics`
3. **File Characteristics**: Output from the diagnostic script for problematic files
4. **Steps to Reproduce**: Configuration used, processing script, sample data (if possible)

.. _collect-diagnostics:

Collect Diagnostic Information
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

**Quick diagnostic script** (run this and include output in your report):

.. code-block:: python

   import sys, platform
   from pathlib import Path
   from importlib.metadata import version

   def collect_diagnostics(output_dir: Path, problem_file: Path = None):
       """Collect diagnostic information for bug reports."""
       # System & package info
       print(f"Python: {sys.version}")
       print(f"Platform: {platform.platform()}\n")

       print("Packages:")
       for pkg in ["skippy", "lasio", "wellpathpy", "pandas", "numpy", "utm"]:
           try:
               print(f"  {pkg}: {version(pkg)}")
           except:
               print(f"  {pkg}: NOT INSTALLED")

       # Log summary
       if output_dir.exists() and (output_dir / "gdt.log").exists():
           lines = (output_dir / "gdt.log").read_text().splitlines()
           successes = len([l for l in lines if "completed without error" in l])
           failures = len([l for l in lines if "failed during" in l])
           print(f"\nLogs: {successes + failures} processed, {successes} success, {failures} failed")

       # Problem file info
       if problem_file and problem_file.exists():
           import lasio
           las = lasio.read(problem_file)
           size_mb = problem_file.stat().st_size / 1024 / 1024
           print(f"\nFile: {problem_file.name} ({size_mb:.1f}MB)")
           print(f"Curves: {len(las.curves)}, Depth: {las.index.min():.1f}-{las.index.max():.1f}")

   # Usage: collect_diagnostics(Path("outputs"), Path("problem.las"))

See Also
--------

For more information:

- :doc:`basic_usage` - Getting started and examples
- :doc:`configuration` - Configuration options
- :doc:`architecture` - System architecture
- :doc:`domain_knowledge` - Petrophysical concepts

For issues and contributions, see the `GitHub repository <https://github.com/GeologicalSurveyOfWesternAustralia/skippy>`_.
