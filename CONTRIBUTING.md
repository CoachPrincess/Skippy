# Contributing
- [Introduction](#introduction)
- [Code of Conduct](#code-of-conduct)
- [How to contribute](#how-to-contribute)
- [Getting started](#getting-started)
- [Coding Guidelines](#coding-guidelines)

## Introduction

Thank you for considering contributing to GSWA's Skippy project! Contributions are welcomed and encouraged. This document details the contribution process.

Skippy is a tool to make bulk edits to petrophysical LAS files, according to a Subject Matter Experts (*a petrophysicists*) requirements. Many decisions for this project are made in coordination with an expert geologist, to suit their specific needs!

As it stands, Skippy is stable enough to use to generate AI-ready datasets, and can be adjusted for different datasets through the SME config. That being said, some great contributions to the Skippy project would include:
- New custom Steps to handle more use-cases, such as;
    - unit conversion
    - data anomaly detection
- Config validation helper script - to assist the SME in maintaining their SME_config,
- Mnemonic extraction helper script - to identify and collate aliases used in the input data,
- Improving tests and bug finding/fixing.

## Code of Conduct

This project follows the [DMPE Code of Conduct](https://www.wa.gov.au/organisation/department-of-mines-petroleum-and-exploration/statement-of-business-ethics-dmpe).
By contributing, you agree to the expectations under this code.
Please report unacceptable behaviour to [gdi.contact@dmpe.wa.gov.au](mailto:gdi.contact@dmpe.wa.gov.au?subject=Skippy%20behaviour).
Please be respectful and constructive in all interactions.

## How to contribute

### Report a bug

Please let us know if something is not working as expected. If you have identified a security vulnerability report it directly to [gdi.contact@dmpe.wa.gov.au](mailto:gdi.contact@dmpe.wa.gov.au?subject=Skippy%20vulnerability). 

**Before reporting a bug** 
- Make sure you are using the latest version/are using code from the main branch.
- Ensure the issue is not due to incompatible environments or dependencies. Read the [documentation](https://gswa-skippy.readthedocs.io/en/latest/) to ensure your environment is compatible.
- Check [GitHub issues](https://github.com/Geological-Survey-of-Western-Australia/Skippy/issues) to see if the bug has already been reported. If a similar open issue has already been raised, please add it as a comment rather than making a new issue.

**When reporting a bug**
- If you cannot find an open issue describing the problem, please [open a new one](https://github.com/Geological-Survey-of-Western-Australia/Skippy/issues/new/choose). 
- Provide a clear and descriptive title.
- Outline the expected versus actual behaviour. Include steps to reproduce the bug.
- Include OS, platform, and package details.
- Include error messages and screenshots when useful. 

### Suggest a new feature/enhancement

Please let us know if there are additional features or enhancements to the code that can improve Skippy.

**Before suggesting a new feature/enhancement** 
- Make sure you are using the latest version/are using code from the main branch.
- Read the [documentation](https://gswa-skippy.readthedocs.io/en/latest/) to ensure the feature/enhancement has not been implemented.
- Check [GitHub issues](https://github.com/Geological-Survey-of-Western-Australia/Skippy/issues) to see if the feature/enhancement has already been suggested. 

When suggesting a feature, provide a clear and descriptive title, and explain how the suggestion improves the project. Describe the current behaviour of the code, and how the suggestion would change it. Provide examples and use cases when useful.

### Patch a bug or implement a new feature/enhancement

To contribute code to [the project] open a new GitHub pull request. Ideally each patch should be linked with a bug identified in [GitHub issues](https://github.com/Geological-Survey-of-Western-Australia/Skippy/issues).

**When contributing code** 
- Ensure that the PR description has a clear and descriptive title.
- Identify the bug or new feature/enhancement in in [GitHub issues](https://github.com/Geological-Survey-of-Western-Australia/Skippy/issues). If there is not yet an issue for your contribution, please open a new issue and link it with your PR.
- Describe your change and how it addresses a known bug, improves performance, or enhances the Skippy project.
- Explain alternate designs, and why the proposed change was selected
- Describe potential drawbacks or impacts of the change.
- Describe the verification process to ensure bugs weren't introduced.

## Getting started

### Which branch to use

[Describe branches, and which is the main branch contributors should use]

### Setting up a development environment

To contribute to this project, please follow the steps below to set up a local development environment:

1. Clone the repository and download the project to your local machine using Git:
    ```
    git clone https://github.com/Geological-Survey-of-Western-Australia/Skippy.git
    cd skippy
    ```

2. Create an environment and install dependencies

    ```
    conda create -n skippy -f environment.yaml
    conda activate skippy
    ```
    or (depending on availability of `environment.yaml` or `pyproject.toml`)
    ```
    pip install pyproject.toml
    ```

### GitHub Issues

[GitHub issues](https://github.com/Geological-Survey-of-Western-Australia/Skippy) is the primary method for tracking changes and updates to Skippy. The following tags are available when submitting an issue:
- **discussion (code):** These are inquiries regarding the functionality of the code. Depending on the inquiry, these can become **bug** or **new feature/enhancement** issues.
- **discussion (geoscience):** These are inquiries regarding the geoscience and research aspects of the project. Depending on the inquiry, these can become **bug** or **new feature/enhancement** issues.
- **proposal:** These are suggestions for new ideas or functionality that require larger discussions with [project members]. A proposal can become a **new feature/enhancement** 
- **bug:** These track issues with the code. Any security vulnerability should be reported directly to [gdi.contact@dmpe.wa.gov.au](mailto:gdi.contact@dmpe.wa.gov.au?subject=Skippy%20vulnerability).
- **new feature/enhancement:** These track specific features or enhancements requests.

### Pull Requests

We welcome contributions via pull requests (PRs). To help maintain code quality and consistency, please follow these guidelines when submitting a PR:

**How to Format Your Pull Request**

Use a clear and descriptive title that summarizes the purpose of the PR.
In the PR description, include:
- A brief overview of the changes made.
- The issue number(s) the PR addresses (if applicable).
- The motivation for the change and its expected impact.
- Any alternative approaches considered.
- Any known limitations or side effects.

**Testing and Verification**

Review the developer install notes in the documentation about how this project performs unit testing.

If your changes affect functionality, include or update unit tests where applicable. Verify that your changes do not break existing functionality.
If your contribution includes new features, consider adding example usage or updating relevant documentation.

**Review Process**

Once submitted, your PR will be reviewed by a maintainer. You may be asked to make changes or clarify aspects of your contribution. Please be responsive to feedback and open to discussion.

## Coding Guidelines

### Style guide

This project adopts the PEP 8 style guide to ensure consistency and readability across the project, using the Black formatter. Contributors are encouraged to write clear, descriptive docstrings for all functions and classes, and to use comments where necessary to explain code decisions. Well-documented code helps others understand and build upon your work, and is essential for maintaining quality in collaborative projects.
