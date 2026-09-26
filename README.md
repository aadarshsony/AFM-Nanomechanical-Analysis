# AFM Nanomechanical Analysis

Python workflows for processing AFM force spectroscopy and WaveMode Nanomechanical Analysis (NMA) data, including Young's modulus mapping and contact-point analysis.

## Overview

This repository contains two related analysis workflows:

- **Static force spectroscopy:** conversion of Nanosurf NHF force maps followed by force-curve processing and Hertz-model fitting.
- **WaveMode NMA:** conversion of Nanosurf NHF WaveMode data followed by Free Wave/Deflection processing, force-curve reconstruction, contact-point detection and Hertz-model fitting.

The two workflows remain separate because their raw-data construction and preprocessing are different. Shared scientific functions are kept in `src/common/fitting_models.py`.

## Repository structure

```text
AFM-Nanomechanical-Analysis/
├── README.md
├── requirements.txt
├── src/
│   ├── common/
│   │   └── fitting_models.py
│   ├── static/
│   │   ├── nhf_to_txt.py
│   │   └── youngs_modulus.py
│   └── wavemode/
│       ├── nhf_to_txt.py
│       └── youngs_modulus.py
├── examples/
│   ├── static/
│   └── wavemode/
├── docs/
│   ├── workflow.md
│   └── methodology.md
└── results/
```

Experimental data are intentionally not included in the repository.

## Main analysis components

### 1. NHF conversion

The converter scripts use Nanosurf NHF data and export intermediate text/CSV data for subsequent analysis.

- `src/static/nhf_to_txt.py` — static force-map extraction.
- `src/wavemode/nhf_to_txt.py` — general NHF extraction including WaveMode NMA data.

### 2. Contact-point detection

`find_piecewise_contact()` analyses the force curve using piecewise linear fitting, noise estimation, slope constraints and a continuity penalty to identify a candidate transition into the contact region.

### 3. Hertz fitting

For supported lipid bilayer samples, the analysis includes an optional finite-thickness
(bottom-effect) correction to account for the influence of the underlying
substrate on the measured mechanical response.

The correction uses the sample thickness and tip radius together with the
measured indentation when calculating the corrected Hertzian response.

### 4. Young's modulus maps

The static and WaveMode analysis scripts process force curves across a spatial map and generate Young's modulus and indentation outputs. Results can also be exported to Excel and Gwyddion formats.

## Requirements

Python 3.10+ is recommended.

Install the standard Python dependencies with:

```bash
pip install -r requirements.txt
```

The NHF conversion scripts additionally require the Nanosurf Python interface (`nanosurf`), supplied with the relevant Nanosurf software/environment.

Gwyddion output requires the `gwyfile` Python package.

## Usage

The analysis scripts currently use graphical file-selection dialogs. Run them from a Python environment in which the dependencies and Nanosurf interface are available.

For example, from the repository root:

```bash
python src/static/nhf_to_txt.py
python src/static/youngs_modulus.py
python src/wavemode/nhf_to_txt.py
python src/wavemode/youngs_modulus.py
```

The scripts prompt for the required input files and analysis parameters.

## Scientific notes

The Young's modulus calculation is based on Hertzian contact mechanics with Poisson's ratio set to 0.5 in the shared model unless otherwise specified. The fitting workflow also supports an optional finite-thickness correction. Contact-point determination is handled separately from the Hertz fit.

The numerical results depend on experimental calibration, tip radius, deflection sensitivity, spring constant, baseline treatment, contact-point determination, indentation range and sample geometry. These parameters should therefore be reported with quantitative results.

## Data policy

Raw NHF files, force maps, experimental height maps and generated result files are not included. Users should keep experimental data outside the repository unless there is an appropriate reason and permission to publish them.

## Status

Research/analysis code. The repository is intended to document and share the analysis workflow rather than provide a general-purpose AFM software package.
