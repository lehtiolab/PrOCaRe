# PrOCaRe manuscript - reproducing figures and tables

This repository provides analysis code, supporting data and the Supplementary Files for the manuscript

*Transforming the Precision Oncology Case Report Literature into Structured Clinical Evidence using Large Language Models*

by Maximilian Kordes, Rodrigo Dienstmann, Laura Gheorghe, Ali Razzak, Caroline Wåhlgren, Markus Jonsson, Dmitrii Rudakovskii, Oscar Wiklander, Janne Lehtiö, and David Tamborero.

---

This repository is intended to provide readers and reviewers with access to the Supplementary Files cited in the manuscript and reproduce results presented in the manuscript and its supplementary material.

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
├── README.md          # Repository overview
├── .gitignore
├── manuscript/
│   ├── README.md
│   ├── README_Linux.md
│   ├── requirements.txt
│   ├── data/           # Curated input files (restore if omitted)
│   ├── supp_files/     # Supplementary files
│   ├── scripts/        # Jupyter notebooks and Figure 2 R scripts
│   │   └── figure2/
│   └── output/         # Generated results (not tracked by Git)
└── workflow/           # PDF extraction and normalization
    └── README.md
```

## Data files

The following input files are **expected** in `manuscript/data/`. They were **not included** in the archive reviewed for this update; restore them before publication and before attempting a fresh rerun:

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
| `PrOCaRe_website_evaluation.tsv` | Participant- and clinical-case-level results of the PrOCaRe website evaluation, used for Figure 5B. |

## Running the analyses on Windows (Command Prompt)

These instructions are for **Windows `cmd.exe`**. **[To run on Linux (tested on Debian 12), click here.](README_Linux.md)** After cloning, change to the **`manuscript/` directory** before executing the commands below. All figure/table paths are relative to that directory, which is the working directory for the manuscript analyses.

### Step 1: Get the repository

Install Git if necessary, open Command Prompt, and run:

```cmd
git clone https://github.com/lehtiolab/PrOCaRe.git
cd PrOCaRe\manuscript
```

Alternatively, download the repository ZIP from GitHub, extract it, and open Command Prompt in its `manuscript` subdirectory. A GitHub account or SSH key is not needed to clone a public repository over HTTPS.

### Step 2: Run Figures 1, 3, 4, 5B and supplementary analyses (Python/Jupyter)

The notebooks were developed using **Python 3.10.12** and **JupyterLab 4.3.5**. The Python package versions are listed in `requirements.txt`. Install Python 3.10 if necessary; ensure the Windows Python launcher (`py`) is available.

Create and activate a virtual environment:

```cmd
py -3.10 -m venv venv
venv\Scripts\activate
```

Install packages and launch JupyterLab:

```cmd
python -m pip install -r requirements.txt
python -m jupyterlab
```

JupyterLab will normally open in a browser. Navigate to `scripts/`, open the notebook associated with the desired figure or table in the mapping above, select the kernel from the virtual environment, and choose **Kernel → Restart Kernel and Run All Cells**.

The notebooks assume their working directory is `scripts/` (for example, `../data/aggreg_data_V6.tsv` for inputs and `../output/` for generated results). They also include saved outputs that can be inspected on GitHub without running JupyterLab.

When finished, save any changes and stop JupyterLab with **Ctrl+C** in the Command Prompt where it was launched. To leave the virtual environment, run `deactivate`.

### Step 3: Run Figure 2 (R)

Install [R](https://www.r-project.org/) if needed. The Figure 2 assessment projects require **R 4.1 or later**; the source-support script was tested with **R 4.6.2**. The Python virtual environment is not used for R.

Install the required R packages (once per R installation) directly from Command Prompt:

```cmd
Rscript -e "install.packages(c('readxl', 'ggplot2', 'ggalluvial', 'svglite'), repos='https://cloud.r-project.org')"
```

If Windows cannot find `Rscript`, replace `Rscript` in these commands with the full path to `Rscript.exe`; for example, `"C:\R-4.6.2\bin\Rscript.exe"`.

Verify the packages:

```cmd
Rscript -e "library(readxl); library(ggplot2); library(ggalluvial); library(svglite)"
```

No output and no error indicate that the packages loaded successfully.

Run the three Figure 2 analyses from the **`manuscript/` directory**:

**Figure 2A — manuscript classification**

```cmd
Rscript scripts\figure2\Figure2A_per-manuscript\run_all.R
```

For workbook validation rules, statistics, and output details, see the [Figure 2A project README](scripts/figure2/Figure2A_per-manuscript/README.md).

**Figures 2B–C — per-variable curation and accuracy**

```cmd
Rscript scripts\figure2\Figure2BC_per-field\run_all.R
```

For workbook validation rules, publication-clustered bootstrap, boundary intervals, and output details, see the [Figures 2B–C project README](scripts/figure2/Figure2BC_per-field/README.md).

**Figure 2D — source support**

```cmd
Rscript scripts\figure2\Figure2D_audit_cluster_bootstrap.R
```

The Figure 2D script prints its numerical results; it does not generate the assembled panel graphic. The Figure 2A and Figures 2B–C projects write output files under `output/`.

## Reproducibility notes

- For the original LLM processing of PDF manuscripts and subsequent normalization, see the [workflow README](../workflow/README.md).
- Use the package versions specified in `requirements.txt` for Python analyses. The Python notebooks' saved output represents a prior execution; rerunning all cells in a fresh kernel provides an independent check.
- Figure 2 R-projects export individual figures and CSV result files. The exact composite figure assembly is not included among the supplied scripts.
