# PrOCaRe manuscript - reproducing figures and tables

This repository provides analysis code and supporting data for the manuscript describing **PrOCaRe (Precision Oncology Case Reports)**. It is intended to help readers and reviewers inspect and reproduce the results, figures, and supplementary tables.

The Python analyses are supplied as Jupyter notebooks (`.ipynb`) with saved outputs. **You can inspect these notebooks directly on GitHub without installing Python or JupyterLab.** To rerun the analyses, follow the instructions below.

## Repository structure

```text
PrOCaRe/
├── README.md
├── requirements.txt
├── .gitignore
├── data/                 # Input datasets (TSV files)
├── scripts/              # Python notebooks and R script(s)
│   ├── PAPER_F1_corpus_numbers.ipynb
│   ├── PAPER_F3_cohort_descriptives.ipynb
│   ├── PAPER_F4_procare_rarity.ipynb
│   ├── PAPER_Supp_Figure_pancancer.ipynb
│   ├── PAPER_Supp_table_other_markers.ipynb
│   ├── PAPER_Supp_Table_outcome_per_biomarker_type.ipynb
│   ├── PAPER_Supp_Table_therapy_line.ipynb
│   ├── PAPER_Supp_Table_toxicity_associations.ipynb
│   └── procare_audit_cluster_bootstrap.R
└── output/               # Generated results (not tracked by Git)
```

## Supporting data

The following files are provided in `data/`:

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

## Python analyses (Jupyter notebooks)

| Notebook | Analysis |
| --- | --- |
| `PAPER_F1_corpus_numbers.ipynb` | Publication corpus and DOI counts. |
| `PAPER_F3_cohort_descriptives.ipynb` | Cohort descriptives, temporal trends, rarity scenarios, and outcomes. |
| `PAPER_F4_procare_rarity.ipynb` | Cancer and biomarker rarity, regulatory approvals, and adverse-event analyses. |
| `PAPER_Supp_Figure_pancancer.ipynb` | Pan-cancer consistency analysis and supplementary figure. |
| `PAPER_Supp_table_other_markers.ipynb` | Additional molecular markers, including PD-L1, MSI, and TMB. |
| `PAPER_Supp_Table_outcome_per_biomarker_type.ipynb` | Treatment outcomes grouped by biomarker type. |
| `PAPER_Supp_Table_therapy_line.ipynb` | Treatment-line analyses. |
| `PAPER_Supp_Table_toxicity_associations.ipynb` | Toxicity association analyses. |

### Requirements and installation

The notebooks were developed with **Python 3.10.12** and **JupyterLab 4.3.5**. Python package dependencies and their versions are recorded in `requirements.txt`.

Clone the repository and change into its root directory:

```bash
git clone git@github.com:lehtiolab/PrOCaRe.git
cd PrOCaRe
```

Create and activate a virtual environment:

**Windows (Command Prompt):**

```cmd
py -3.10 -m venv .venv
.venv\Scripts\activate
```

**Linux/macOS:**

```bash
python3.10 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Launch JupyterLab:

```bash
python -m jupyterlab
```

JupyterLab normally opens in a local browser window. Navigate to `scripts/`, open a notebook, and select the Python kernel associated with your virtual environment. Choose **Kernel → Restart Kernel and Run All Cells** to reproduce its calculations and figures.

The notebooks include saved outputs, so they can also be viewed directly on GitHub without executing them. Newly generated tables and figures are written to `outputs/` where configured by the analysis.

### File paths

The notebooks use relative paths to input files under `data/` and output files under `outputs/`; **no `.env` file is required**. The notebooks assume that their working directory is `scripts/` (for example, a notebook can read `../data/aggreg_data_V6.tsv`). Open the notebooks from `scripts/` in JupyterLab and run them without changing this working directory.

The `outputs/` directory is created by the analyses where necessary and its generated contents are excluded from Git. Some notebooks create intermediate result files used by subsequent cells, so run the cells in their original order.

## R analysis

The repository also contains `scripts/procare_audit_cluster_bootstrap.R`.

Install [R](https://www.r-project.org/) and the packages required by the script. The script has been tested with R 4.6.2. For example, install the confirmed `readxl` dependency in R:

```r
install.packages("readxl")
```

From the `scripts/` directory, run:

```bash
Rscript procare_audit_cluster_bootstrap.R
```

Ensure the script's input paths are relative to the location from which it is run. **Before submission:** check for any additional R package dependencies and document them here.

## Reproducibility notes

- Use the versions in `requirements.txt` when reproducing the Python analyses. The package `adjustText` is used for optional scatter-plot label placement; confirm and pin its version when available.
- Saved notebook outputs reflect a prior execution. To independently reproduce results, rerun all cells in a fresh kernel.
- Outputs may contain minor differences in plot label placement or rendering across platforms.
- Input data and notebooks should be reviewed for public-release suitability before the repository is made public.

## License

[Add the intended code and data licenses, or remove this section until they have been decided.]
