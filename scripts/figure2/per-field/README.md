# PrOCaRe per-field assessment

## Requirements

R 4.1 or later, the assessment workbook, and four R packages:

```r
install.packages(c("readxl", "ggplot2", "ggalluvial", "svglite"),
                 repos = "https://cloud.r-project.org")
```

Install once. On macOS, use the available binary packages when offered.

## Run

1. Extract the ZIP, keeping `run_all.R` and the `R` subfolder together.
2. In R or RStudio, run:

```r
Sys.unsetenv(c("PROCARE_OUTPUT_DIR", "PROCARE_MAIN_SHEET",
               "PROCARE_BOOTSTRAP_REPS", "PROCARE_SEED"))
Sys.setenv(PROCARE_INPUT_FILE = file.choose()) # Select the Excel workbook.
source(file.choose())                        # Select the extracted run_all.R.
```

No working-directory change is required. The workbook may have any filename.
Results are written to `per_field_assessment` beside the workbook. Subsequent
runs replace the corresponding result files. The workbook is never modified.

## Configuration

| Environment variable | Default / purpose |
| --- | --- |
| `PROCARE_INPUT_FILE` | Required: full workbook path, including `.xlsx` |
| `PROCARE_OUTPUT_DIR` | `per_field_assessment` beside the workbook |
| `PROCARE_MAIN_SHEET` | `LLM extraction and assessment` |
| `PROCARE_BOOTSTRAP_REPS` | `10000` (minimum 1000) |
| `PROCARE_SEED` | `20261118` |

`Sys.setenv()` sets values for the current R session. To retain the input path
across sessions, add `PROCARE_INPUT_FILE="/full/path/workbook.xlsx"` to the user
`.Renviron` file and restart R. Do not publish a personal `.Renviron` file.
To restore an optional default, use `Sys.unsetenv("VARIABLE_NAME")`.

From a terminal with `PROCARE_INPUT_FILE` already set:

```sh
Rscript /path/to/PrOCaRe_per-field_assessment/run_all.R
```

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
