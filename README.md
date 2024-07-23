# Skippy - Petrophysical Consolidation 

## Overview
Petrophysical logging and submission has been going for x number years.
This code base was created to do X

### **Processing Stages**
This code base does X, Y, Z by doing A,B,C
For example, it renames file columns by loading 

---

## Data Access
You can get the data from somewhere, 

---

## Quickstart Guide
Set the execution policy to the current user and the policy to remote signed.
```
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

Create the virtual environment at the location "./venv", note this code was written for 3.11. Thus we also expect your installed python version to be 3.11.
```
py -3.11 -m venv ./.venv
```

Activate the virtual environment by navigating to the activate file in the following location. 
```
./.venv/Scripts/activate
```

Once in the environment pip install the requirements. Check this worked correctly by navigating to `./venv/Lib/site-packages` to see all the packages have been installed.
```
pip install -r requirements.txt
```
Now that you have the correct execution environment you can either 

---

## Captured Domain Knowledge

Logging operators encode domain specific understanding of the tools and operations in the naming convetions of the meta-data and column titles. This section captures some of these knowledge:

- Resistivity and conductivity are reciprocal properties. Whilst most of the data captured is in resistivity (measured in OHMM), conductivity (which is traditionally measured in Siemens), may have it's units noted as MMHO (ie the opposite of OHMM).

---

## Acknowledgements
This project was completed as part of ___ by the __JULIES TEAM NAME___ with implementation support from the Geoscience Data Integrations Team.

- Julie Cass - Domain Expert 
    - <_email_>
- Tasman Gillfeather-Clark - Implementation Support
    - tasman.gillfeather-clark@dimirs.gov.wa.etc

## Liscencing
This project utilises [lasio](https://pypi.org/project/lasio/) for document parsing and [wellpathpy](https://pypi.org/project/wellpathpy/) to compute deviation path respectively. It does so without modification to the above packaging in any way. 

The code developed and distributed found in this project is distributed under a CC-BY-4.0 liscence. 