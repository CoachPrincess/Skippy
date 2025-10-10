Petrophysical Logging Background
=================================

.. note::
   Key takeaways are summarized in :doc:`background`. This page provides extended background for readers needing additional context.

This guide introduces fundamental petrophysical logging concepts for non-geoscientists.

What is Petrophysical Logging?
-------------------------------

Petrophysical logging (wireline logging or well logging) measures rock properties in drillholes to understand:

* **Rock types** and physical properties
* **Fluid content** (oil, gas, water) in formations
* **Structural geology** of subsurface formations
* **Resource potential** for oil, gas, minerals, or groundwater

.. note::
   Petrophysical logging can also be performed during drilling using **Logging-While-Drilling (LWD)** or **Measurement-While-Drilling (MWD)** tools. However, wireline logging is still the most common method.

How Logging Works
-----------------

The Drilling Process
~~~~~~~~~~~~~~~~~~~~

1. **Drilling**: A drill rig creates a hole deep into the Earth's crust
2. **Logging**: Specialized instruments are lowered into the hole on a cable (wireline)
3. **Measurement**: Sensors record continuous measurements as they are pulled up through the hole
4. **Data Recording**: Measurements are saved as digital files, typically in LAS format

Common Measurements (Curves)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Skippy processes various types of measurements, each providing different information:

**Gamma Ray (GR)**

  * **What it measures**: Natural radioactivity of rocks
  * **Why it's useful**: Helps identify rock types (shales are typically more radioactive)
  * **Units**: gAPI (API units - American Petroleum Institute standard)

**Density (DENS)**
  * **What it measures**: Bulk density of rock formations
  * **Why it's useful**: Indicates porosity and rock type
  * **Units**: g/cm³ (grams per cubic centimetre)

**Resistivity (RESD, RESM, RESS)**
  * **What it measures**: Electrical resistance of rocks and fluids
  * **Why it's useful**: High resistivity often indicates oil/gas presence
  * **Units**: Ω·m (ohm-meters)

**Neutron Porosity (NEUT)**
  * **What it measures**: Hydrogen content, indicating fluid-filled pores
  * **Why it's useful**: Estimates rock porosity
  * **Units**: Porosity units (p.u.) or fraction (v/v), often shown as decimal (e.g. 0.25) or percent (25%)


**Caliper (CAL)**
  * **What it measures**: Diameter of the borehole
  * **Why it's useful**: Quality control for other measurements
  * **Units**: in (inches)

**Spontaneous Potential (SP)**
  * **What it measures**: Natural electrical potential difference between borehole fluid and formation water
  * **Why it's useful**: Helps identify permeable formations
  * **Units**: Millivolts (mV)

**Photoelectric factor (PE)**
  * **What it measures**: Photoelectric absorption cross section
  * **Why it's useful**: Distinguishes lithologies (e.g., limestone vs dolomite vs sandstone)
  * **Units**: Barns/electron (B/E), commonly abbreviated as PeF

**Compressional/Shear slowness (DTC/DTS)**
	* **What it measures**: Acoustic slowness (the reciprocal of acoustic velocity)
	* **Why it’s useful**: Provides compressional (P-wave) and shear (S-wave) slowness values, useful for porosity estimation, rock mechanical properties, and seismic tie
	* **Units**: μs/ft (microseconds per foot) or μs/m (microseconds per metre)

Standard Curves Processed by Skippy
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Skippy processes a comprehensive curve set:

- **Formation Evaluation**: CAL, DENS, DCOR, DTC, DTS, GR, NEUT, PE, resistivity suite (RESD1/RESD2/RESM/RESS), SP
- **Spectral Gamma Ray**: POTA, THOR, URAN
- **Porosity Curves**: SPOR, DPOR
- **Survey Logs**: MD, INC, AZI

For complete curve lists and operator-specific aliases, see :doc:`domain_knowledge`.

The LAS File Format
-------------------

**What is LAS?**

LAS (Log ASCII Standard) is the industry standard for well log data. Most data uses LAS 2.0 format, organizing measurements and metadata into structured sections.

For complete file structure and examples, see :doc:`LAS_file_structure`.

Data Quality Challenges
-----------------------

Why Skippy is Needed
~~~~~~~~~~~~~~~~~~~~

Petrophysical logging data faces challenges that Skippy addresses:

**Inconsistent Naming**

* Same measurement called "GR", "GAMMA_RAY", "GAMM", or "GRAV"
* Different operators use different conventions

**Unit Variations**

* Density in g/cm³, kg/m³, or other units
* Resistivity in OHMM or MMHO (reciprocal units)

**Missing Metadata**

* Incomplete well location information
* Missing measurement parameters
* Inconsistent depth references

**Data Format Issues**

* Different LAS file versions
* Encoding problems
* Structural variations

Depth References
----------------

Understanding Depth Measurements
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

**Measured Depth (MD)**

* **Definition**: Actual distance along wellbore path
* **Use**: Primary depth reference in Skippy
* **Importance**: Follows actual borehole trajectory

**True Vertical Depth (TVD)**

* **Definition**: Straight-line vertical distance from surface
* **Use**: Calculated from deviation surveys
* **Importance**: Relates to geological formations

**Deviation Surveys**

* **Purpose**: Record borehole trajectory
* **Components**:
  - **MD**: Measured depth points
  - **INC**: Inclination angle from vertical
  - **AZI**: Azimuth direction (compass bearing)

Geological Context
------------------

Why This Data Matters
~~~~~~~~~~~~~~~~~~~~~

**Resource Exploration**
  * Oil and gas companies use logs to identify productive zones
  * Mining companies locate ore deposits
  * Water resource managers find aquifers

**Scientific Research**
  * Geologists study Earth's structure and history
  * Environmental scientists monitor groundwater
  * Geothermal energy developers locate heat sources

**Engineering Applications**
  * Foundation design for buildings and infrastructure
  * Tunnel and excavation planning
  * Geohazard assessment

WAPIMS Database Integration
---------------------------

**What is WAPIMS?**

The Western Australian Petroleum and Geothermal Information Management System contains:

* Well location data
* Drilling records
* Production information
* Regulatory compliance data

.. note::
   WAPIMS hosts petroleum and geothermal exploration well data. Mineral exploration data is managed in other databases (e.g., WAMEX in Western Australia).

**Skippy's Integration**

Skippy uses WAPIMS to:

* Validate well identifiers and locations
* Retrieve missing metadata
* Ensure data consistency
* Support automated quality control

Industry Standards
------------------

**Data Standards**

* **LAS**: Log ASCII Standard for file format
* **API**: American Petroleum Institute measurement standards
* **CWLS**: Canadian Well Logging Society guidelines

**Regulatory Context (Western Australia)**

* Department of Mines, Industry Regulation and Safety (DMIRS) oversight
* Mandatory submission of LAS-format well logs under petroleum regulations
* Data sharing and public access provisions
* Long-term data preservation mandates

Summary
-------

Skippy addresses petrophysical data challenges by implementing expert knowledge in automated workflows, ensuring geoscience data remains accessible and useful for current and future applications.
