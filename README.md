# PrOCaRe manuscript - reproducing figures and tables

This repository provides analysis code and supporting data for the manuscript 

*Transforming the Precision Oncology Case Report Literature into Structured Clinical Evidence using Large Language Models*

by Maximilian Kordes, Rodrigo Dienstmann, Laura Gheorghe, Ali Razzak, Caroline Wåhlgren, Markus Jonsson, Dmitrii Rudakovskii, Oscar Wiklander, Janne Lehtiö, David Tamborero

---

It is intended to help readers and reviewers inspect and reproduce results presented in the manuscript and its supplementary material.

Python analyses are supplied as Jupyter notebooks (`.ipynb`) with saved outputs. **The notebooks can be viewed directly on GitHub without installing Python or JupyterLab.** To rerun them, follow the instructions below. Analyses associated with Figure 2 are provided as R scripts.

## Results and analysis scripts

| Manuscript result | Analysis script or project |
| --- | --- |
| Figure 1 | `scripts/Figure1_corpus_numbers.ipynb` |
| Figure 2A | `scripts/figure2/Figure2A_per-manuscript/run_all.R` |
| Figure 2B | `scripts/figure2/Figure2BC_per-field/run_all.R` |
| Figure 2C | `scripts/figure2/Figure2BC_per-field/run_all.R` |
| Figure 2D | `scripts/figure2/Figure2D_audit_cluster_bootstrap.R` |
| Figure 3 | `scripts/Figure3_cohort_descriptives.ipynb` |
| Figure 4 | `scripts/Figure4_procare_rarity.ipynb` |
| Figure 5B | `scripts/Figure5_manual_vs_procare.ipynb` |
| Supplementary Figure 1 | `scripts/Supp_Figure1_pancancer.ipynb` |
| Supplementary Table 1 | `scripts/Supp_Table1_outcome_per_biomarker_type.ipynb` |
| Supplementary Table 2 | `scripts/Supp_Table2_other_markers.ipynb` |
| Supplementary Table 3 | `scripts/Supp_Table3_therapy_line.ipynb` |
| Supplementary Table 4 | `scripts/Supp_Table4_toxicity_associations.ipynb` |

**Note:** The final figures included in the manuscript have been further refined for visual presentation and may therefore differ aesthetically from the programmatically generated outputs, while preserving the underlying data and numerical results.

## Repository structure

```text
PrOCaRe/
├── README.md
├── requirements.txt
├── .gitignore
├── data/                                # Input TSV and Excel files (see below)
│   ├── aggreg_data_V6.tsv
│   ├── PrOCaRe_per-manuscript_assessment.xlsx
│   ├── PrOCaRe_per-field_assessment.xlsx
│   └── ... other input files
├── scripts/
│   ├── Figure1_corpus_numbers.ipynb
│   ├── Figure3_cohort_descriptives.ipynb
│   ├── Figure4_procare_rarity.ipynb
│   ├── Figure5_manual_vs_procare.ipynb
│   ├── Supp_Figure1_pancancer.ipynb
│   ├── Supp_Table1_outcome_per_biomarker_type.ipynb
│   ├── Supp_Table2_other_markers.ipynb
│   ├── Supp_Table3_therapy_line.ipynb
│   ├── Supp_Table4_toxicity_associations.ipynb
│   └── figure2/
│       ├── Figure2D_audit_cluster_bootstrap.R
│       ├── Figure2A_per-manuscript/
│       │   ├── run_all.R
│       │   ├── README.md
│       │   └── R/                     # Support scripts
│       └── Figure2BC_per-field/
│           ├── run_all.R
│           ├── README.md
│           └── R/                     # Support scripts
└── output/                            # Generated results (not tracked by Git)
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
| `PrOCaRe_per-field_assessment.xlsx` | Reviewed per-variable extraction and adjudication input for Figures 2B-C. |
| `whole_manuscript_extraction_audit.xlsx` | Whole-manuscript extraction audit, used for Figure 2D. |
| `PrOCaRe_website_evaluation.tsv` | Participant-level results of the PrOCaRe website evaluation |

## Getting the repository

For a public repository, clone using HTTPS (no SSH key setup needed):

```bash
git clone https://github.com/lehtiolab/PrOCaRe.git
cd PrOCaRe
```

Alternatively, download the ZIP archive from GitHub and extract it.

## Running analyses for Figures 1, 3, 4, 5, and supplementary results (Python/Jupyter)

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

### Installing R and required packages

The analyses for Figure 2 are implemented in R. The assessment projects require **R 4.1 or later**; the source-support script was tested with **R 4.6.2**.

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

### Figure 2A: Manuscript classification

```cmd
Rscript scripts\figure2\Figure2A_per-manuscript\run_all.R
```

For workbook validation rules, statistical methods, and output details, see the [Figure 2A README](scripts/figure2/Figure2A_per-manuscript/README.md).

### Figures 2B-C: Per-variable curation and accuracy

```cmd
Rscript scripts\figure2\Figure2BC_per-field\run_all.R
```

For workbook validation rules, the publication-clustered bootstrap and boundary intervals, and output details, see the [Figures 2B–C README](scripts/figure2/Figure2BC_per-field/README.md).

### Figure 2D: Source support

From the repository root, run:

```bash
Rscript scripts/figure2/Figure2D_audit_cluster_bootstrap.R
```

The script prints the results; it does not produce the assembled Figure 2D plot.

## Reproducibility notes

- Use the package versions specified in `requirements.txt` for Python analyses. The Python notebooks' saved output represents a prior execution; rerunning all cells in a fresh kernel provides an independent check.
- Figure 2 R-projects export individual figures and CSV result files. The exact composite figure assembly is not included among the supplied scripts.
