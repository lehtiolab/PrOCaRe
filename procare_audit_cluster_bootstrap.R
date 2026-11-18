# PrOCaRe whole-manuscript extraction audit
# Requires: install.packages("readxl")
library(readxl)

file <- "/Users/maximilian.kordes/Library/CloudStorage/OneDrive-KarolinskaInstitutet/Desktop/Research projects/ProCaRe - Precison Oncology Case Reports - systematic review/3 - Data/Accuracy assessments/2026-05-18 whole-manuscript extraction audit/2026-10-23 Whole manuscript extraction audit_6.xlsx"

raw <- as.data.frame(read_excel(file, sheet = "Whole manuscript audit"))
# The 'doi' row marks the start of each manuscript's block of fields.
raw$key <- trimws(as.character(raw$key))
raw$status <- trimws(as.character(raw$`Final support`))
raw$manuscript_id <- cumsum(!is.na(raw$key) & raw$key == "doi")
raw$doi <- ifelse(raw$key == "doi", as.character(raw$value), NA_character_)
raw$doi <- rep(raw$doi[which(raw$key == "doi")], times = diff(c(which(raw$key == "doi"), nrow(raw) + 1L)))

# Keep only the manuscript blocks and audit-relevant classifications.
audit <- raw[raw$manuscript_id > 0 &
             !is.na(raw$key) &
             raw$status %in% c("Supported", "Not supported"), ]
audit$supported <- as.integer(audit$status == "Supported")

# Each manuscript is the independent unit for resampling.
by_paper <- aggregate(supported ~ manuscript_id + doi, data = audit,
                      FUN = function(x) c(n_supported = sum(x), n_evaluable = length(x)))
counts <- as.data.frame(by_paper$supported)
by_paper <- cbind(by_paper[c("manuscript_id", "doi")], counts)
by_paper$fraction <- by_paper$n_supported / by_paper$n_evaluable

stopifnot(nrow(by_paper) == 30L)

n_supp <- sum(by_paper$n_supported)
n_eval <- sum(by_paper$n_evaluable)
pooled <- n_supp / n_eval

# Nonparametric cluster bootstrap: sample manuscripts with replacement,
# retaining all evaluable fields within each sampled manuscript.
set.seed(20261027)
B <- 10000L
boot <- replicate(B, {
  ix <- sample.int(nrow(by_paper), size = nrow(by_paper), replace = TRUE)
  sum(by_paper$n_supported[ix]) / sum(by_paper$n_evaluable[ix])
})
ci <- unname(quantile(boot, c(0.025, 0.975), type = 7))

med <- median(by_paper$fraction)
iqr_limits <- unname(quantile(by_paper$fraction, c(0.25, 0.75), type = 7))

cat(sprintf("Manuscripts: %d\n", nrow(by_paper)))
cat(sprintf("Supported: %d / %d (%.2f%%)\n", n_supp, n_eval, 100 * pooled))
cat(sprintf("95%% manuscript-clustered bootstrap CI: %.2f–%.2f%%\n",
            100 * ci[1], 100 * ci[2]))
cat(sprintf("Median manuscript-level support: %.2f%% (IQR %.2f–%.2f%%)\n",
            100 * med, 100 * iqr_limits[1], 100 * iqr_limits[2]))

by_paper <- by_paper[order(by_paper$fraction), ]
print(by_paper, row.names = FALSE)

# Optional export of manuscript-level results.
# write.csv(by_paper, "procare_audit_per_manuscript.csv", row.names = FALSE)
