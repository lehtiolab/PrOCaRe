# PrOCaRe publication-level classification analysis

Scripts for visualizing initial and adjudicated publication classifications, summarizing disagreement categories, and calculating sensitivity and specificity.

## Requirements and execution

R and the packages `readxl`, `ggplot2`, `ggalluvial`, and `svglite` are required. **RStudio is optional; the analysis can be reproduced directly using `Rscript` in a terminal.**

For installation instructions and the command to run the analysis from the `manuscript/` directory, follow the [main README — Running Figure 2 analyses (R)](../../../README.md#running-figure-2-analyses-r).

The standard entry point is `run_all.R`; it locates `data/PrOCaRe_per-manuscript_assessment.xlsx` relative to the `manuscript/` directory and writes results to `output/figure2_manuscript/`. No input/output environment variables or working-directory changes are required. The input workbook is not modified. Running the script again replaces generated files with the same names.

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

## Statistical method

The publication is the unit of analysis, with adjudicated eligibility as the reference standard. Sensitivity is TP/(TP + FN), and specificity is TN/(TN + FP). Two-sided 95% Wilson score confidence intervals are calculated without continuity correction, assuming independent publications.

## Outputs

- Sankey diagram and disagreement-category pie chart: PDF, PNG and SVG vector graphics.
- Classification flows, confusion counts, category counts and performance estimates with confidence intervals: CSV.
- Performance results and statistical method: plain text.
- Input checksum and run details: `analysis_provenance.txt`.
- R and package versions: `sessionInfo.txt` when using `run_all.R`.

All analyses save their outputs to `output/figure2_manuscript/` in the repository. The folder is created automatically. Output files with matching names are overwritten. The input workbook is not modified.
