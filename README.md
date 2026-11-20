# PrOCaRe manuscript — reproducing figures and tables

This repository provides analysis code and supporting data for the manuscript describing **PrOCaRe (Precision Oncology Case Reports)**. It is intended to help readers and reviewers inspect and reproduce results presented in the manuscript and its supplementary material.

Python analyses are supplied as Jupyter notebooks (`.ipynb`) with saved outputs. **The notebooks can be viewed directly on GitHub without installing Python or JupyterLab.** To rerun them, follow the instructions below. Analyses associated with Figure 2 are provided as R scripts.

## Results and analysis scripts

| Manuscript result | Analysis script or project | Description |
| --- | --- | --- |
| Figure 1 | `scripts/PAPER_F1_corpus_numbers.ipynb` | Publication corpus counts and selection statistics |
| Figure 2A | `scripts/figure2/per-manuscript/run_all.R` | Publication-level LLM versus human classification, adjudication, and disagreement categories |
| Figure 2B | `scripts/figure2/per-field/run_all.R` | Agreement and adjudication flow for extracted variables |
| Figure 2C | `scripts/figure2/per-field/run_all.R` | Initial and adjudicated per-variable accuracy with confidence intervals |
| Figure 2D | `scripts/figure2/procare_audit_cluster_bootstrap.R` | Source-support proportion and manuscript-clustered bootstrap confidence interval |
| Figure 3 | `scripts/PAPER_F3_cohort_descriptives.ipynb` | Cohort descriptives and related visualizations |
| Figure 4 | `scripts/PAPER_F4_procare_rarity.ipynb` | Cancer and biomarker rarity and related analyses |
| Supplementary Figure 1 | `scripts/PAPER_Supp_Figure_pancancer.ipynb` | Pan-cancer analysis |
| Supplementary Table 1 | `scripts/PAPER_Supp_Table_outcome_per_biomarker_type.ipynb` | Outcomes by biomarker type |
| Supplementary Table 2 | `scripts/PAPER_Supp_table_other_markers.ipynb` | Other molecular markers |
| Supplementary Table 3 | `scripts/PAPER_Supp_Table_therapy_line.ipynb` | Treatment line analyses |
| Supplementary Table 4 | `scripts/PAPER_Supp_Table_toxicity_associations.ipynb` | Toxicity associations |

**Figure 2 note:** The R projects export individual charts and numerical tables, not the exact assembled four-panel Figure 2 image. In particular, the supplied disagreement-category plotting scripts produce pie charts, whereas the final figure shows horizontal category bars. The Figure 2D script reports the numbers used in that panel rather than generating the panel graphic.

## Repository structure

```text
PrOCaRe/
├── README.md
├── requirements.txt
├── .gitignore
├── data/                                # Input TSV and Excel files
│   ├── aggreg_data_V6.tsv
│   ├── PrOCaRe_per-manuscript_assessment.xlsx
│   ├── PrOCaRe_per-field_assessment.xlsx
│   └── ... other input files
├── scripts/
│   ├── PAPER_F1_corpus_numbers.ipynb
│   ├── PAPER_F3_cohort_descriptives.ipynb
│   ├── PAPER_F4_procare_rarity.ipynb
│   ├── PAPER_Supp_Figure_pancancer.ipynb
│   ├── PAPER_Supp_table_other_markers.ipynb
│   ├── PAPER_Supp_Table_outcome_per_biomarker_type.ipynb
│   ├── PAPER_Supp_Table_therapy_line.ipynb
│   ├── PAPER_Supp_Table_toxicity_associations.ipynb
│   └── figure2/
│       ├── procare_audit_cluster_bootstrap.R
│       ├── per-manuscript/
│       │   ├── run_all.R
│       │   ├── README.md
│       │   └── R/                     # Support scripts
│       └── per-field/
│           ├── run_all.R
│           ├── README.md
│           └── R/                     # Support scripts
└── output/                             # Generated results (not tracked by Git)
```

## Supporting data

The following input files are provided in `data/`:

| File | Description |
| --- | --- |
| `aggreg_data_V6.tsv` | Main PrOCaRe dataset containing patient, biomarker, treatment, and clinical outcome information. |
| `FREEZE_v1_all_dois_ordered_by_year_info.tsv` | Publication metadata and information on literature selection and processing. |
| `title_tone_adjudicated.tsv` | LLM-assisted classification of publication titles according to the clinical findings emphasized. |
| `cancer_rarity_adjudicated.tsv` | LLM-assisted rarity classifications of cancer diagnoses. |
| `biomarker_rarity_adjudicated.tsv` | LLM-assisted prevalence classifications of molecular biomarkers within cancer diagnoses. |
| `regulatory_approval_adjudicated_audit.tsv` | LLM-assisted regulatory approval assessments of reported biomarker-guided treatments. |
| `PrOCaRe_alteration_timing_merge_lookup.tsv` | Reviewed classifications of the timing of additional molecular alterations relative to treatment (primary vs. acquired resistance). |
| `AE_adjudicated_audit.tsv` | LLM-assisted classification of reported adverse events against regulatory safety information. |
| `PrOCaRe_individual_AEs_extracted.tsv` | Individual adverse events extracted from published cases. |
| `PrOCaRe_AE_canonical_mapping.tsv` | Harmonization of adverse-event descriptions into standardized terms. |
| `PrOCaRe_anticancer_combination_approval_FDA_or_EMA.tsv` | EMA/FDA approval status of anticancer drug combinations. |
| `PrOCaRe_per-manuscript_assessment.xlsx` | Reviewed publication-level classification and adjudication input for Figure 2A. |
| `PrOCaRe_per-field_assessment.xlsx` | Reviewed per-variable extraction and adjudication input for Figures 2B–C. |

## Getting the repository

For a public repository, clone using HTTPS (no SSH key setup needed):

```bash
git clone https://github.com/lehtiolab/PrOCaRe.git
cd PrOCaRe
```

Alternatively, download the ZIP archive from GitHub and extract it.

## Running analyses for Figures 1, 3, 4 and supplementary results (Python/Jupyter)

### Requirements

The notebooks were developed using **Python 3.10.12** and **JupyterLab 4.3.5**. Required package versions are listed in `requirements.txt`.

Create and activate a virtual environment in the repository root:

**Windows (Command Prompt):**

```cmd
py -3.10 -m venv venv
venv\Scripts\activate
```

**Linux/macOS:**

```bash
python3.10 -m venv venv
source venv/bin/activate
```

Install packages and launch JupyterLab:

```bash
python -m pip install -r requirements.txt
python -m jupyterlab
```

Navigate to `scripts/` in JupyterLab, open the notebook for the desired figure/table, select the kernel associated with the virtual environment, then choose **Kernel → Restart Kernel and Run All Cells**.

The notebooks assume the working directory is `scripts/`. For example, they read `../data/aggreg_data_V6.tsv` and write outputs to `../output/` where configured. Saved outputs can also be inspected directly on GitHub without rerunning the notebooks.

## Running Figure 2 analyses (R)

Install R. The original Figure 2 assessment projects state **R 4.1 or later**; the standalone bootstrap script was tested with **R 4.6.2**. Install the R packages once:

### Installing R and required packages

The analyses for Figure 2 are implemented in R.

1. Download and install R from https://www.r-project.org/ if it is not already installed.
2. Open a terminal (Windows Command Prompt, PowerShell, or a Linux/macOS terminal).
3. Install the required R packages using the following command:

```bash
Rscript -e "install.packages(c('readxl', 'ggplot2', 'ggalluvial', 'svglite'), repos='https://cloud.r-project.org')"
```

This installs the packages from CRAN (the Comprehensive R Archive Network). Installation is only required once.

**Note:** The command assumes that `Rscript` is available on your system's `PATH`. On Windows, if the command is not recognized, use the full path to `Rscript.exe` in your R installation directory, for example:

```cmd
"C:\R-4.6.2\bin\Rscript.exe" -e "install.packages(c('readxl', 'ggplot2', 'ggalluvial', 'svglite'), repos='https://cloud.r-project.org')"
```

To verify the installation, run:

```bash
Rscript -e "library(readxl); library(ggplot2); library(ggalluvial); library(svglite)"
```

If this completes without errors, all required packages are available.

The Figure 2 scripts can then be executed using the commands in the following section.

The assessment projects use Excel workbooks in `data/`. They currently require `PROCARE_INPUT_FILE` to identify the workbook. The commands below work in **Windows Command Prompt**, starting from the repository root. On Linux/macOS use `export PROCARE_INPUT_FILE=...` and `export PROCARE_OUTPUT_DIR=...` instead of `set`.

### Figure 2A — Manuscript classification

```cmd
set "PROCARE_INPUT_FILE=%CD%\data\PrOCaRe_per-manuscript_assessment.xlsx"
set "PROCARE_OUTPUT_DIR=%CD%\output\figure2_manuscript"
Rscript scripts\figure2\per-manuscript\run_all.R
```

This analysis produces a classification flow diagram, disagreement-category chart, classification counts, and sensitivity/specificity results with 95% Wilson confidence intervals. See `scripts/figure2/per-manuscript/README.md` for input validation and output details.

### Figures 2B–C — Per-variable curation and accuracy

```cmd
set "PROCARE_INPUT_FILE=%CD%\data\PrOCaRe_per-field_assessment.xlsx"
set "PROCARE_OUTPUT_DIR=%CD%\output\figure2_fields"
Rscript scripts\figure2\per-field\run_all.R
```

This analysis produces flow and accuracy plots, adjudication-category summaries, and CSV files with numerator/denominator counts and confidence intervals. By default the confidence intervals use **10,000 publication-clustered bootstrap replicates**, with fixed seed **20261118**. See `scripts/figure2/per-field/README.md` for details of the boundary interval method and the analysis settings.

### Figure 2D — Source support

From the repository root, run:

```bash
Rscript scripts/figure2/procare_audit_cluster_bootstrap.R
```

This script computes the percentage of extracted items supported by the source publications and its 95% manuscript-clustered bootstrap confidence interval. For the supplied source-support data, the expected summary is **1,716/1,748 supported (98.17%)**, 95% CI **97.26–98.95%** from **30 manuscripts**. The script prints the results; it does not produce the assembled Figure 2D plot. **Verify any input-file paths in this standalone script before running from the repository root.**

## Reproducibility notes

- Use the package versions specified in `requirements.txt` for Python analyses. The Python notebooks' saved output represents a prior execution; rerunning all cells in a fresh kernel provides an independent check.
- Figure 2 R projects export individual figures and CSV result files. The exact composite figure assembly is not included among the supplied scripts.
- Newly generated files in `output/` are excluded from version control. Input files in `data/` should not be overwritten.
- The R assessment projects can accept additional optional environment variables to control output paths, workbook sheet names, and bootstrap settings. See their accompanying READMEs.

## License

[Specify the intended code and data licenses, or omit this section until decided.]
