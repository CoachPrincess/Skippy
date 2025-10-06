LAS (Log ASCII Standard)
=============================

.. note::
   A concise LAS overview appears in :doc:`background`. This page retains the full explanation of LAS 2.0 sections and common data issues.

lasio
-----
`lasio <https://github.com/kinverarity1/lasio?tab=readme-ov-file#lasio>`_ (version 0.31) is the Python package used in this project to interact with LAS files.
It provides functionality for reading and writing LAS files, as well as modifying parameter mnemonics (data header names).


CWLS LAS 2.0
------------
The Canadian Well Logging Society maintains and publishes several versions of the LAS Standard `on their website. <https://www.cwls.org/products/#products-las>`_
Importantly, despite the existence of a modern LAS 3.0 standard, most petrophysical log data is captured and stored in the `LAS 2.0 Standard (last updated 2017) <https://www.cwls.org/wp-content/uploads/2017/02/Las2_Update_Feb2017.pdf>`_.

The structure and syntax of a LAS file is highly important. As described in the 2.0 standard, there are a number of Mandatory and optional sections for data and metadata.
These include:

.. list-table:: Section data contents
   :widths: 25 25
   :header-rows: 0

   * - Version
     - Metadata
   * - Well
     - Metadata
   * - Curve
     - Metadata
   * - Parameter
     - Metadata
   * - Other
     - Metadata
   * - ASCII log data
     - Data

Metadata items should have one value for the entire well.
Data items have any number of columns of data, indexed against DEPTH, TIME, or a generic INDEX.

Each item of metadata has a mnemonic (*name*), an optional unit, a value, and an optional description.
These fields are delimited by various characters, per the standard.

LAS File Structure Example
---------------------------

A typical LAS 2.0 file follows this structure:

.. code-block:: none
   :linenos:

   ~VERSION INFORMATION
   VERS.                          2.0 :   CWLS LOG ASCII STANDARD -VERSION 2.0
    WRAP.                          NO  :   ONE LINE PER DEPTH STEP

   ~WELL INFORMATION
   #MNEM.UNIT              DATA                       DESCRIPTION
   #----- -----            ----------               -------------------------
   STRT    .M              1670.0000                :START DEPTH
   STOP    .M              1660.0000                :STOP DEPTH
   STEP    .M              -0.1250                  :STEP
   NULL    .               -999.25                  :NULL VALUE
   COMP    .       ANY OIL COMPANY INC.             :COMPANY
   WELL    .       AAAAA_2            :WELL
   FLD     .       WILDCAT                          :FIELD
   LOC     .       12-34-12-34W5M                   :LOCATION
   PROV    .       ALBERTA                          :PROVINCE
   SRVC    .       ANY LOGGING COMPANY INC.         :SERVICE COMPANY
   DATE    .       13-DEC-86                        :LOG DATE
   UWI     .       100123401234W500                 :UNIQUE WELL ID

   ~CURVE INFORMATION
   #MNEM.UNIT              API CODES                   CURVE DESCRIPTION
   #------------------     ------------              -------------------------
    DEPT   .M                                       :  1  DEPTH
    DT     .US/M           60 520 32 00             :  2  SONIC TRANSIT TIME
    RHOB   .K/M3           45 350 01 00             :  3  BULK DENSITY
    NPHI   .V/V            42 890 00 00             :  4  NEUTRON POROSITY
    SFLU   .OHMM           07 220 04 00             :  5  SHALLOW RESISTIVITY
    SFLA   .OHMM           07 222 01 00             :  6  SHALLOW RESISTIVITY
    ILM    .OHMM           07 120 44 00             :  7  MEDIUM RESISTIVITY
    ILD    .OHMM           07 120 46 00             :  8  DEEP RESISTIVITY

   ~PARAMETER INFORMATION
   #MNEM.UNIT              VALUE             DESCRIPTION
   #--------------     ----------------      -----------------------------------------------
    MUD    .               GEL CHEM        :   MUD TYPE
    BHT    .DEGC           35.5000         :   BOTTOM HOLE TEMPERATURE
    BS     .MM             200.0000        :   BIT SIZE
    FD     .K/M3           1000.0000       :   FLUID DENSITY
    MATR   .               SAND            :   NEUTRON MATRIX
    MDEN   .               2710.0000       :   LOGGING MATRIX DENSITY
    RMF    .OHMM           0.2160          :   MUD FILTRATE RESISTIVITY
    DFD    .K/M3           1525.0000       :   DRILL FLUID DENSITY
    DATUM  .               EKB             :   ELEVATION REFERENCE
    EKB    .M              25.5            :   ELEVATION KELLY BUSHING
    LATI   .DEG            -31.9505        :   LATITUDE
    LONG   .DEG            115.8605        :   LONGITUDE

   ~OTHER
        Note: The logging tools became stuck at 625 metres causing the data
        between 625 metres and 615 metres to be invalid.

   ~A  DEPTH     DT    RHOB        NPHI   SFLU    SFLA      ILM      ILD
   1670.000   123.450 2550.000    0.450  123.450  123.450  110.200  105.600
   1669.875   123.450 2550.000    0.450  123.450  123.450  110.200  105.600
   1669.750   123.450 2550.000    0.450  123.450  123.450  110.200  105.600

(Example adapted from the `lasio project documentation <https://lasio.readthedocs.io/en/latest/writing.html>`_.)

The Version, Well, and Curve sections are mandatory, while Parameter and Other sections are optional but commonly used.

Common Data Issues
------------------

Because LAS files are captured under field conditions, several data quality problems are common:

* **Inconsistent naming conventions** – Vendors use different mnemonics for the same curve. Skippy normalises these via the expert configuration's ``Curve_alias`` and ``Param_alias`` mappings (HarmoniseParams and HarmoniseCurves steps).
* **Missing metadata** – Key well parameters (UWI, coordinates, elevation references like EKB/EDF/ERT) may be absent. The HarmoniseParams step fills these fields by combining existing LAS values with database lookups or user-supplied DataFrames.
* **Unit inconsistencies** – The same measurement can be logged in different units. The HarmoniseCurves and MergeCurves steps standardise metadata and resolve duplicates, while the ConvertUnits step derives consistent spatial coordinates from LATI/LONG.
* **Data gaps, nulls, and duplicate curves** – Tools may produce gaps or multiple curve versions. The MergeCurves step merges indexed duplicates (e.g. GR, GR:1, GR:2) by filling gaps from multiple sources, ensuring downstream analysis handles a single consolidated curve per alias.

Together these stages yield LAS files with consistent naming, complete metadata, and standardised coordinate information ready for reliable multi-well analysis and database storage.

For full alias tables and quality thresholds, see :doc:`domain_knowledge`.

For detailed configuration of curve and parameter aliases, see :doc:`expert_config_reference`.
