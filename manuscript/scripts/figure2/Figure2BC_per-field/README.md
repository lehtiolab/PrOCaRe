# PrOCaRe per-field assessment

## Requirements and execution

R 4.1 or later and the R packages `readxl`, `ggplot2`, `ggalluvial`, and `svglite` are required. **RStudio is optional; it is not required to reproduce the manuscript results.**

For installation instructions and the command to run the analysis from the `manuscript/` directory, follow the [main README — Running Figure 2 analyses (R)](../../../README.md#running-figure-2-analyses-r).

The standard entry point is `run_all.R`; it locates its input workbook at `data/PrOCaRe_per-field_assessment.xlsx` relative to the `manuscript/` directory and writes results to `output/figure2_fields/`. It does not need any `PROCARE_INPUT_FILE` or `PROCARE_OUTPUT_DIR` settings, and it does not change the working directory. The input workbook is not modified. Running the script again replaces its generated files with the same names.

### Optional analysis settings

| Environment variable | Default / purpose |
| --- | --- |
| `PROCARE_MAIN_SHEET` | `LLM extraction and assessment` |
| `PROCARE_BOOTSTRAP_REPS` | `10000` (minimum 1000) |
| `PROCARE_SEED` | `20261118` |

The standard reproducibility run uses these defaults. The main README contains the commands for running the analysis; no environment variables need to be set for that run.

## Workbook format

Columns are matched by their header names, so an extra row-number column is
supported. Required headers:

- `field`, `value`, `Assessment`, `Comments`, `Adjudication classification`
- `molecular_markers_normalized (biomarker "yes")`
- `Biomarker "yes" comments`, `Biomarker "yes" classification`

Publication blocks begin with `doi`; patient and treatment blocks use
`## patient ...` and `## treatment ...`. Assessments are `TRUE`, `FALSE`, or
`TRUE after review` (Excel Boolean TRUE/FALSE values are supported).
Blank assessments are not observations and are not counted as errors.
Only the 13 benchmark fields defined in `R/common.R` are analyzed. The separate
biomarker “yes” assessment is its own field. Other fields are ignored.

The script stops on invalid assessments, duplicate benchmark items, missing
identifiers, unresolved adjudication categories, or inconsistent final statuses.
It identifies the Excel row requiring correction. All required benchmark fields
must contain at least one assessment. `TRUE after review` means an initial
disagreement resolved in favor of the LLM; `FALSE` means an adjudicated LLM error.

## Outputs

All analysis files use the prefix `PrOCaRe_per-field_assessment`:

- `sankey`, `field_accuracy`, and `adjudication_categories`: each in SVG, PNG
  (300 dpi), and PDF. SVG has a transparent background; PNG/PDF have white backgrounds.
- `statistics.csv`: initial agreement and adjudicated accuracy, numerators,
  denominators, publication counts, 95% confidence limits, and CI diagnostics.
- `categories.csv`: adjudication counts and percentages, with separate columns
  for the main fields and biomarker “yes”.
- `records.csv`: benchmark assessments, source Excel rows, comments, and categories.
- `bootstrap.rds`: bootstrap estimates and reproducibility settings.
- `analysis_details.txt` and `session_info.txt`: input checksum, settings, and R versions.

The three figure scripts use the shared reader and statistics through
`run_all.R`; run the entry point to regenerate all results consistently.
Descriptive summaries are calculated directly from the assessment rows, without
using cached workbook statistics. Confidence intervals use 10,000 publication-level
bootstrap resamples by default. At 0% or 100% observed accuracy, a conservative exact boundary interval replaces
the degenerate bootstrap interval. It uses the number of contributing
publications, not the number of items, as the independent sample size. At 100%,
the lower limit is `0.025^(1/G)` and the upper limit is 1, where `G` is the
number of contributing publications. The 0% case is symmetric.

This bound assumes a common marginal item accuracy conditional on publication
size and independent publications, while allowing arbitrary dependence within
a publication. It is conservative under these assumptions, including complete
within-publication dependence. It is not an assumption-free interval for an
arbitrarily heterogeneous, size-dependent accuracy. It uses the Clopper-Pearson
boundary formula implemented by base R `binom.test()`; no new package is needed.
Reference: https://stat.ethz.ch/R-manual/R-devel/library/stats/html/binom.test.html

Asterisks identify these boundary intervals in the accuracy figure. The
`ci_method` and `boundary_fallback` columns identify the method for each result.
The saved bootstrap draws remain the original resamples; boundary limits are
calculated separately and are not percentiles of those degenerate draws.
