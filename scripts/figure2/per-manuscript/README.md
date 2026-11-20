# PrOCaRe publication-level classification analysis

Scripts for visualizing initial and adjudicated publication classifications, summarizing disagreement categories, and calculating sensitivity and specificity.

## Requirements

R with the following packages:

```r
install.packages(c("readxl", "ggplot2", "ggalluvial", "svglite"))
```

## Input

Input workbook: `PrOCaRe_per-manuscript_assessment.xlsx`, containing two sheets:

| Sheet | Required columns |
|---|---|
| `Random sample` | DOI, LLM assessment, Human assessment, Initial classification, Adjudicated classification |
| `Adjudication classification` | The same columns, plus Category; one row per initially conflicting publication |

Assessments must be `YES` or `NO`. Initial classifications must be `TRUE POS`, `TRUE NEG` or `CONFLICTING`. Adjudicated classifications must be `TRUE POS`, `TRUE NEG`, `FALSE POS` or `FALSE NEG`, defined relative to the LLM prediction.

Category labels:

- Eligible treatment missed by LLM
- Eligible treatment missed by expert
- Biomarker role misunderstood by LLM
- Biomarker role misunderstood by expert
- Other eligibility criteria mistake by LLM
- Other eligibility criteria mistake by expert
- Unmapped

Headers are case-insensitive. Blank rows and summary tables below the publication records are ignored. Duplicate DOIs, missing or inconsistent classifications, and discrepancies between sheets stop the analysis. Blank or unrecognized categories are counted as `Unmapped` and exported for review.

## Run

Open `PrOCaRe_per-manuscript_assessment.Rproj` in RStudio to set the project directory, then set the input file and run:

```r
Sys.setenv(PROCARE_INPUT_FILE = "/path/to/PrOCaRe_per-manuscript_assessment.xlsx")
source("run_all.R")
```

To select the workbook interactively:

```r
Sys.setenv(PROCARE_INPUT_FILE = file.choose())
```

To run an individual analysis from the project directory:

```r
source("R/01_classification_sankey.R")
source("R/02_disagreement_categories_pie.R")
source("R/03_sensitivity_specificity_ci.R")
```

From a terminal:

```sh
export PROCARE_INPUT_FILE="/path/to/PrOCaRe_per-manuscript_assessment.xlsx"
Rscript run_all.R
```

SVG files are exported using `svglite` at the same dimensions as the PDF and PNG figures.

## Configuration

| Environment variable | Default |
|---|---|
| `PROCARE_INPUT_FILE` | Required: full workbook path |
| `PROCARE_OUTPUT_DIR` | `per_manuscript_assessment` beside the workbook |
| `PROCARE_MAIN_SHEET` | `Random sample` |
| `PROCARE_CATEGORY_SHEET` | `Adjudication classification` |

Set optional variables with `Sys.setenv()` before running. To restore the output-folder and sheet-name defaults, run `Sys.unsetenv(c("PROCARE_OUTPUT_DIR", "PROCARE_MAIN_SHEET", "PROCARE_CATEGORY_SHEET"))`. For persistent configuration, copy `.Renviron.example` to `.Renviron`, enter the paths and restart R. The local `.Renviron` file is excluded from version control.

## Statistical method

The publication is the unit of analysis, with adjudicated eligibility as the reference standard. Sensitivity is TP/(TP + FN), and specificity is TN/(TN + FP). Two-sided 95% Wilson score confidence intervals are calculated without continuity correction, assuming independent publications.

## Outputs

- Sankey diagram and disagreement-category pie chart: PDF, PNG and SVG vector graphics.
- Classification flows, confusion counts, category counts and performance estimates with confidence intervals: CSV.
- Performance results and statistical method: plain text.
- Input checksum and run details: `analysis_provenance.txt`.
- R and package versions: `sessionInfo.txt` when using `run_all.R`.

All analyses save their outputs in a `per_manuscript_assessment` subfolder beside the Excel workbook unless `PROCARE_OUTPUT_DIR` is set. The folder is created automatically. Output files with matching names are overwritten. The input workbook is not modified.
